"""Time-aware sequence alignment and conservative span-level Bayes decisions."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import asdict, replace
from pathlib import Path
from statistics import mean

from rapidfuzz.distance import Levenshtein

from .config import Hypothesis, Word, render

CALIBRATION = json.loads(Path(__file__).with_name("calibration.json").read_text())


def key(text: str) -> str:
    return (
        "".join(
            c
            for c in unicodedata.normalize("NFKC", text).casefold()
            if c.isalnum() or unicodedata.category(c).startswith("M")
        )
        or text.strip()
    )


def align(a: list[Word], b: list[Word]) -> list[tuple[int | None, int | None]]:
    """Levenshtein alignment with temporal tie breaking, including epsilon arcs."""
    n, m = len(a), len(b)
    left, right = [key(w.text) for w in a], [key(w.text) for w in b]
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    back = [bytearray(m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0], back[i][0] = i, 1
    for j in range(1, m + 1):
        dp[0][j], back[0][j] = j, 2
    for i, x in enumerate(left, 1):
        for j, y in enumerate(right, 1):
            delta = abs(a[i - 1].mid - b[j - 1].mid)
            sub = 0.0 if x == y else 0.8 + 0.2 * Levenshtein.normalized_distance(x, y)
            costs = (
                dp[i - 1][j - 1] + sub + min(1.25, 0.22 * delta),
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
            )
            dp[i][j] = min(costs)
            back[i][j] = costs.index(dp[i][j])
    pairs = []
    i, j = n, m
    while i or j:
        move = back[i][j]
        if move != 2:
            i -= 1
        if move != 1:
            j -= 1
        pairs.append((i if move != 2 else None, j if move != 1 else None))
    return pairs[::-1]


def calibrate(source: str, p: float) -> float:
    bins = CALIBRATION.get(source)
    if bins is None:
        return min(0.985, max(0.08, p))
    return bins[sum(p >= edge for edge in [0.35, 0.65, 0.85, 0.95])]


def mark(h: Hypothesis, threshold: float) -> None:
    """Flag suspicious loops. Never remove a real repetition on this evidence alone."""
    forms = [key(w.text) for w in h.words]
    for i, w in enumerate(h.words):
        if w.confidence < threshold:
            w.flags.append("low")
        for size in range(1, 7):
            if i + 3 * size <= len(forms) and forms[i : i + size] * 3 == forms[i : i + 3 * size]:
                for token in h.words[i : i + 3 * size]:
                    if "loop" not in token.flags:
                        token.flags.append("loop")


def retry(h: Hypothesis, threshold: float) -> bool:
    if not h.words or any("loop" in w.flags for w in h.words):
        return True
    risk = sum(max(0.0, threshold - w.confidence) for w in h.words)
    return risk >= 0.22 + 0.012 * len(h.words)


def evidence(words: list[Word], source: str, terms: set[str], paired: bool = False) -> float:
    if not words:
        return 0.0

    # Average calibrated log odds rather than multiplying correlated tokens.
    def weight(w: Word) -> float:
        p = calibrate(("paired:" if paired else "") + source, w.confidence)
        return math.log(p / (1 - p)) + 0.4 * (key(w.text) in terms) - 2 * ("loop" in w.flags)

    return mean(weight(w) for w in words)


def reconcile(
    hyps: list[Hypothesis], vocabulary: str = "", votes: dict[int, dict] | None = None
) -> tuple[list[Word], list[dict]]:
    if len(hyps) == 1:
        return hyps[0].words, []
    a, b = hyps
    terms = {key(t) for t in re.split(r"[,;\n]", vocabulary) if t.strip()}
    pairs = align(a.words, b.words)
    result: list[Word] = []
    decisions = []

    def agrees(pair):
        i, j = pair
        return i is not None and j is not None and key(a.words[i].text) == key(b.words[j].text)

    k = 0
    while k < len(pairs):
        i, j = pairs[k]
        if agrees(pairs[k]):
            x, y = a.words[i], b.words[j]
            t = x.confidence / (x.confidence + y.confidence + 1e-9)
            result.append(
                replace(
                    x,
                    start=t * x.start + (1 - t) * y.start,
                    end=t * x.end + (1 - t) * y.end,
                    flags=list(x.flags),
                )
            )
            k += 1
            continue
        left, right = [], []
        while k < len(pairs) and not agrees(pairs[k]):
            i, j = pairs[k]
            if i is not None:
                left.append(a.words[i])
            if j is not None:
                right.append(b.words[j])
            k += 1
        trained = {a.source, b.source} == {"base.en/5", "parakeet"}
        english = a.language == b.language == "en"
        scores = [
            evidence(ws, h.source if english else "", terms, trained and english)
            for ws, h in zip((left, right), hyps)
        ]
        # A gap has no acoustic probability. Give it neutral evidence unless a
        # competing insertion is weak. Breaking ties always favors the primary.
        prob = 1 / (1 + math.exp(scores[0] - scores[1]))
        selected = int(prob >= 0.66)
        vote = (votes or {}).get(len(decisions))
        if vote and vote["confidence"] >= 0.9 and vote["choice"] in ("A", "B"):
            selected = int(vote["choice"] == "B")
        chosen = (left, right)[selected]
        decisions.append(
            {
                "id": len(decisions),
                "start": min(w.start for w in left + right),
                "end": max(w.end for w in left + right),
                "options": [render(left), render(right)],
                "support_b": round(prob, 4),
                "selected": selected,
                "cloud": vote,
                "offset": len(result),
                "length": len(chosen),
                "primary_length": len(left),
            }
        )
        result.extend(replace(w, flags=w.flags + ["disputed"]) for w in chosen)
    for d in decisions:
        if not d["length"] and result:
            result[min(len(result) - 1, d["offset"])].flags.append("possible omission")
    return result, decisions


def finish(words: list[Word], start: float, end: float) -> list[dict]:
    """Repair crossing timestamps after a splice without inventing new text."""
    out = []
    last = start
    for w in words:
        a = max(last, min(end, w.start))
        b = max(a, min(end, w.end))
        out.append(asdict(replace(w, start=round(a, 3), end=round(b, 3))))
        last = b
    return out
