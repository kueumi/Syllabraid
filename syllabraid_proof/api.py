"""Scoring and scheduling are independent. Replanning never requires a decoder."""

from __future__ import annotations

import json
import math
from bisect import bisect_left
from collections import defaultdict
from collections.abc import Iterable
from functools import lru_cache
from importlib.resources import files
from pathlib import Path

from .formats import combine, parse, units
from .intervals import covered, grid, schedule
from .risk import features, important, probability, token, waveform


@lru_cache(maxsize=1)
def _profile():
    return json.loads(files("syllabraid_proof").joinpath("profile.json").read_bytes())


def disagreement(words: list[dict], other: list[dict]) -> list[str | None]:
    """A nearby match in the second transcript is evidence, never a forced replacement."""
    times = [(w["start"] + w["end"]) / 2 for w in other]
    result = []
    for w in words:
        mid = (w["start"] + w["end"]) / 2
        left = bisect_left(times, mid - 0.6)
        right = bisect_left(times, mid + 0.6)
        if left == right:
            result.append("")
            continue
        key = token(w["text"])
        if any(key == token(other[j]["text"]) for j in range(left, right)):
            result.append(None)
            continue
        best = min(range(left, right), key=lambda j: abs(times[j] - mid))
        result.append(other[best]["text"])
    return result


def _matches(words, glossary):
    phrases = defaultdict(list)
    for entry in glossary:
        canonical, *aliases = (s.strip() for s in entry.split("|"))
        if not canonical:
            continue
        for form in (canonical, *aliases):
            forms = {tuple(token(form[a:b]) for a, b in units(form, split)) for split in (False, True)}
            for parts in sorted(forms):
                if parts and all(parts):
                    phrases[parts[0]].append((list(parts), canonical, form != canonical))
    keys = [token(w["text"]) for w in words]
    for i, t in enumerate(keys):
        for parts, name, alias in phrases[t]:
            if keys[i : i + len(parts)] == parts:
                for w in words[i : i + len(parts)]:
                    w["important"] = True
                words[i]["reasons"].append("Glossary alias" if alias else "Glossary term")
                if alias:
                    words[i]["suggestions"].append(
                        {"source": "glossary", "text": name, "words": len(parts)}
                    )


def analyze(
    data: object,
    *,
    fmt: str = "auto",
    audio: str | Path | None = None,
    duration: float | None = None,
    alternative: object | None = None,
    glossary: Iterable[str] = (),
    estimate: bool = True,
    language: str | None = None,
) -> dict:
    """Import timed words, optionally add WAV evidence, then return a JSON-compatible report."""
    words = parse(data, fmt)
    # A conflicting label wins over a caller's English flag. Unlabelled
    # material does not receive the English profile by default.
    labels = {(w.get("language") or language or "und").lower().split("-")[0] for w in words}
    if language:
        labels.add(language.lower().split("-")[0])
    english = labels == {"en"}
    estimate = estimate and english
    last = words[-1]["end"] if words else 0.0
    levels = None
    if audio is not None:
        levels, seconds = waveform(audio)
        if duration is None:
            duration = seconds
        if duration > seconds + 0.001:
            raise ValueError("Audio is shorter than the supplied duration")
    if duration is None:
        duration = last
    if not math.isfinite(duration) or duration < 0 or duration + 0.001 < last:
        raise ValueError("Duration must cover all words")
    if isinstance(glossary, str):
        glossary = glossary.splitlines()
    alternatives = (
        disagreement(words, parse(alternative)) if alternative is not None else [None] * len(words)
    )
    profile = _profile()
    kind = "wav" if levels is not None else "text"
    heads = profile[kind]
    estimated = 0
    for i, (w, x, alt) in enumerate(zip(words, features(words, levels), alternatives, strict=True)):
        p = sub = ins = delete = expected = None
        reasons = []
        suggestions = []
        if w["confidence"] is not None and not w["approximate"] and estimate:
            estimated += 1
            p = probability(heads["emitted"], x)
            ins = p * probability(heads["insertion"], x)
            sub = p - ins
            delete = probability(heads["deletion"], x)
            expected = p + delete * profile["multiplicity"]
            if p >= 0.20:
                reasons.append("Elevated word risk")
            if delete >= 0.08:
                reasons.append("Check for missing speech")
        if w["approximate"]:
            reasons.append("Approximate word times")
        if w["confidence"] is None:
            reasons.append("No word confidence")
        elif w["confidence"] < 0.7:
            reasons.append("Low decoder confidence")
        if alt is not None:
            reasons.append("Models disagree")
            if alt:
                suggestions.append({"source": "other transcript", "text": alt, "words": 1})
        if (
            w["end"] - w["start"] < 0.045
            or w["end"] - w["start"] > 2.5
            or (i and w["start"] < words[i - 1]["end"])
        ):
            reasons.append("Unusual timing")
        if i and w["start"] - words[i - 1]["end"] > 1.25:
            reasons.append("Long preceding gap")
        if x[13]:
            reasons.append("Nearby repetition")
        if x[14] > 1:
            reasons.append("Unusual local transition")
        if levels is not None and x[17] < -1.25:
            reasons.append("Audio level drops")
        w.update(
            index=i,
            important=important(w["text"]) if english else any(c.isdigit() for c in w["text"]),
            disputed=alt is not None,
            emitted=p,
            substitution=sub,
            insertion=ins,
            deletion=delete,
            expected_errors=expected,
            reasons=reasons,
            suggestions=suggestions,
        )
    _matches(words, glossary)
    total = sum(w["expected_errors"] or 0 for w in words)
    return {
        "schema": 1,
        "duration": duration,
        "words": words,
        "quality": {
            "words": len(words),
            "scoring": "english-profile" if estimated else "heuristic",
            "estimated_words": estimated,
            "expected_errors": total if estimated == len(words) and estimated else None,
            "disagreements": sum(w["disputed"] for w in words),
            "approximate_times": sum(w["approximate"] for w in words),
            "profile": profile["version"] + "-" + kind if estimated else None,
            "scope": "English read speech, Tiny and Parakeet. Transfer estimates may be unreliable. Deletion risk is anchored, not located.",
        },
    }


def weights(
    report: dict,
    *,
    importance: float = 0.0,
    disagreement_bonus: float = 0.0,
    feedback: dict | None = None,
    reviewed: Iterable[int] = (),
) -> list[float]:
    """Expected counts plus optional preference weights. Do not reinterpret as probabilities."""
    ignored = set(reviewed)
    feedback = feedback or {}
    values = []
    for w in report["words"]:
        value = w["expected_errors"]
        if value is None:
            value = 0.15 if w["confidence"] is None else max(0.01, 1 - w["confidence"])
            value += 0.08 * sum(
                r in w["reasons"]
                for r in ["Unusual timing", "Nearby repetition", "Long preceding gap", "Glossary alias"]
            )
        count = feedback.get(token(w["text"]), 0)
        value *= 1 + importance * w["important"] + disagreement_bonus * w["disputed"]
        value *= 1 + count / (2 + count)
        values.append(0.0 if w["index"] in ignored else value)
    return values


def plan(
    report: dict,
    seconds: float,
    *,
    context: float = 0.4,
    method: str = "auto",
    max_cells: int = 8_000_000,
    importance: float = 0.0,
    disagreement_bonus: float = 0.0,
    feedback: dict | None = None,
    reviewed: Iterable[int] = (),
    correction_seconds: float = 4.0,
    setup_seconds: float = 1.0,
    switch_seconds: float = 0.0,
) -> dict:
    """Cap playback plus optional per-clip switch cost in this plan.

    switch_seconds is rounded up to whole 100 ms ticks. If positive, it replaces
    setup_seconds in the separate illustrative workload estimate.
    """
    if not all(
        math.isfinite(x) and 0 <= x <= 1e9
        for x in [
            seconds,
            importance,
            disagreement_bonus,
            correction_seconds,
            setup_seconds,
            switch_seconds,
        ]
    ):
        raise ValueError("Expected finite nonnegative costs, weights and budget")
    words = report["words"]
    values = weights(
        report,
        importance=importance,
        disagreement_bonus=disagreement_bonus,
        feedback=feedback,
        reviewed=reviewed,
    )
    spans = grid(words, report["duration"], context)
    switch = math.ceil(switch_seconds * 10)
    blocks, used = schedule(
        spans,
        values,
        math.floor(seconds * 10 + 1e-7),
        switch=switch,
        method=method,
        max_cells=max_cells,
    )
    selected = [i for i in covered(spans, blocks) if values[i] > 0]
    queue = []
    j = 0
    total = 0.0
    has_estimates = True
    for a, b in blocks:
        start = j
        while j < len(selected) and spans[selected[j]][1] <= b:
            j += 1
        indices = selected[start:j]
        focus = max(indices, key=values.__getitem__)
        w = words[focus]
        gain = sum(values[i] for i in indices)
        expected = sum(words[i]["expected_errors"] or 0 for i in indices)
        known = all(words[i]["expected_errors"] is not None for i in indices)
        has_estimates &= known
        total += expected
        reasons = list(w["reasons"])
        if importance and w["important"]:
            reasons.append("Priority term or number")
        if (feedback or {}).get(token(w["text"])):
            reasons.append("Previously corrected term")
        queue.append(
            {
                "start": a / 10,
                "end": b / 10,
                "seconds": (b - a) / 10,
                "charged_seconds": (b - a + switch) / 10,
                "indices": indices,
                "focus": focus,
                "reasons": reasons or ["Highest combined risk in this interval"],
                "benefit": gain,
                "expected_errors": expected if known else None,
                "text": combine(words[indices[0] : indices[-1] + 1]),
            }
        )
    queue.sort(key=lambda c: -c["benefit"] / c["seconds"])
    listening = sum(b - a for a, b in blocks) / 10
    return {
        "method": used,
        "budget_seconds": seconds,
        "listening_seconds": listening,
        "switch_seconds": switch / 10,
        "charged_seconds": round(listening + len(queue) * switch / 10, 1),
        "queue": queue,
        "expected_errors": total if has_estimates else None,
        "illustrative_work_seconds": (
            listening
            + len(queue) * (switch / 10 if switch else setup_seconds)
            + total * correction_seconds
        )
        if has_estimates
        else None,
    }


def advance(
    report: dict, state: dict, clip: dict, *, corrected: int | None = None, skip: bool = False
) -> dict:
    """Create resumable state. Only explicit token-level correction feedback changes priorities."""
    if corrected is not None and (skip or corrected not in clip["indices"]):
        raise ValueError("Choose a corrected word within the reviewed interval")
    counts = dict(state.get("feedback", {}))
    if corrected is not None:
        key = token(report["words"][corrected]["text"])
        if key:
            counts[key] = counts.get(key, 0) + 1
    return {
        "reviewed": sorted(set(state.get("reviewed", [])).union(clip["indices"])),
        "feedback": counts,
        "spent": round(state.get("spent", 0) + clip.get("charged_seconds", clip["seconds"]), 1),
        "completed": state.get("completed", 0) + int(not skip),
        "skipped": state.get("skipped", 0) + int(skip),
    }


def replan(report: dict, seconds: float, state: dict, **kwargs) -> dict:
    """Plan the remaining seconds. Previously charged audio revisited as context costs time again."""
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Invalid budget")
    return plan(
        report,
        max(0.0, seconds - state.get("spent", 0)),
        reviewed=state.get("reviewed", ()),
        feedback=state.get("feedback", {}),
        **kwargs,
    )
