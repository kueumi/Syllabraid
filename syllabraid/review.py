"""Select a human listening queue independently of the inference budget."""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from .audio import RATE, samples
from .consensus import key
from .routing import allocate


def terminology(words: list[dict], entries: list[str]) -> list[dict]:
    """Match glossary aliases without ever replacing the recognizer's output."""
    index = defaultdict(list)
    for line in entries:
        name, *aliases = [s.strip() for s in line.split("|")]
        if not name:
            continue
        for form in [name, *aliases]:
            parts = tuple(key(t) for t in form.split())
            if parts:
                index[parts[0]].append((parts, name))
    tokens = [key(w["text"]) for w in words]
    result = []
    for i, word in enumerate(tokens):
        for parts, name in index.get(word, ()):
            if tuple(tokens[i : i + len(parts)]) != parts:
                continue
            end = i + len(parts)
            observed = "".join(w["text"] for w in words[i:end]).strip()
            alias = tuple(key(t) for t in name.split()) != parts
            result.append(
                {
                    "first": i,
                    "last": end - 1,
                    "start": words[i]["start"],
                    "term": name,
                    "observed": observed,
                    "alias": alias,
                }
            )
            if alias and "glossary" not in words[i]["flags"]:
                words[i]["flags"].append("glossary")
    return result


def anomalies(words: list[dict], raw: np.ndarray) -> None:
    for i, w in enumerate(words):
        duration = w["end"] - w["start"]
        if duration <= 0 or duration > 3.5:
            w["flags"].append("check timing")
        if not i:
            continue
        a, b = words[i - 1]["end"], w["start"]
        if b - a < 1.2:
            continue
        # Screen for sustained signal between two recognized tokens. Noise may trigger this.
        span = samples(raw[int((a + 0.2) * RATE) : int(min(b - 0.2, a + 8) * RATE)])
        frames = span[: len(span) // 320 * 320].reshape(-1, 320)
        if len(frames) and np.mean(np.mean(frames**2, axis=1) > 0.01**2) > 0.55:
            w["flags"].append("check preceding gap")


def queue(
    words: list[dict], segments: list[dict], seconds: float, *, warning_bonus: bool | None = None
) -> list[dict]:
    """Do not double count uncertainty when fitted probabilities already measure risk."""
    costs = []
    gains = []
    details = []
    for i, seg in enumerate(segments):
        group = words[seg["first"] : seg["last"] + 1]
        flags = sorted({f for w in group for f in w["flags"]})
        expected = sum(w.get("error_probability", 1 - w["confidence"]) for w in group)
        calibrated = all("error_probability" in w for w in group)
        use_flags = (not calibrated) if warning_bonus is None else warning_bonus
        score = expected + (sum(f != "low" for f in flags) if use_flags else 0)
        cost = max(0.25, seg["end"] - seg["start"])
        costs.append(cost)
        gains.append(score)
        details.append(
            {
                "index": i,
                "start": seg["start"],
                "seconds": cost,
                "flags": flags,
                "score": score,
                "calibrated": calibrated,
            }
        )
    selected = allocate(costs, gains, seconds)
    return [details[i] for i in sorted(selected, key=lambda i: (-gains[i] / costs[i], i))]
