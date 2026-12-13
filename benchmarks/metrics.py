from __future__ import annotations

import unicodedata

import numpy as np
from rapidfuzz.distance import Levenshtein
from scipy.optimize import linear_sum_assignment


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).casefold().replace("’", "'").replace("'", "")
    return " ".join("".join(" " if unicodedata.category(c)[0] in "PS" else c for c in s).split())


def errors(ref: str, hyp: str) -> dict:
    r, h = normalize(ref), normalize(hyp)
    return {
        "nw": len(r.split()),
        "nc": len(r),
        "we": Levenshtein.distance(r.split(), h.split()),
        "ce": Levenshtein.distance(r, h),
    }


def timing(ref: list[dict], hyp: list[dict]) -> dict:
    matched = 0
    total = 0.0
    for tag, i, j, k, l in Levenshtein.opcodes(
        *[[normalize(w["text"]) for w in seq] for seq in (ref, hyp)]
    ):
        if tag == "equal":
            for a, b in zip(ref[i:j], hyp[k:l]):
                total += abs(a["start"] - b["start"]) + abs(a["end"] - b["end"])
                matched += 1
    return {"timestamp_abs": total, "matched": matched, "timed": len(ref)}


def diarization(ref: list[dict], hyp: list[dict]) -> dict:
    """Continuous-time, zero collar DER. Score all overlap, Hungarian remapping."""

    def tracks(turns):
        names = sorted({t["speaker"] for t in turns})
        return {name: i for i, name in enumerate(names)}

    a, b = tracks(ref), tracks(hyp)
    cross = np.zeros((len(a), len(b)))
    change = {}
    for side, seq, names in [(0, ref, a), (1, hyp, b)]:
        for t in seq:
            for x, d in [("start", 1), ("end", -1)]:
                change.setdefault(t[x], []).append((side, names[t["speaker"]], d))
    counts = [np.zeros(len(a)), np.zeros(len(b))]
    prev = duration = total = 0.0
    for t, events in sorted(change.items()):
        dt = t - prev
        x, y = [np.flatnonzero(c > 0) for c in counts]
        duration += dt * len(x)
        total += dt * max(len(x), len(y))
        cross[np.ix_(x, y)] += dt
        for side, i, d in events:
            counts[side][i] += d
        prev = t
    right = cross[linear_sum_assignment(-cross)].sum()
    return {"diarization_error": float(total - right), "speaker_seconds": duration}
