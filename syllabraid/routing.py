"""CPU routing for English. No framework or model downloads at prediction time."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from .config import Hypothesis
from .consensus import key


@lru_cache(maxsize=1)
def profile() -> dict:
    return json.loads(Path(__file__).with_name("router.json").read_text(encoding="utf8"))


def acoustics(x: np.ndarray) -> list[float]:
    """Robust energy, speech modulation, spectral tilt and clipping at 16 kHz."""
    if x.size < 320:
        x = np.pad(x, (0, 320 - x.size))
    frames = x[: len(x) // 320 * 320].reshape(-1, 320)
    db = 10 * np.log10(np.mean(frames**2, axis=1) + 1e-10)
    lo, mid, hi = np.quantile(db, [0.10, 0.5, 0.9])
    zcr = np.mean(np.signbit(frames[:, 1:]) != np.signbit(frames[:, :-1]))
    spectrum = np.abs(np.fft.rfft(frames[::3] * np.hanning(320))) ** 2
    energy = np.mean(spectrum, axis=0) + 1e-12
    features = [
        hi,
        hi - lo,
        hi - mid,
        zcr,
        np.mean(np.abs(np.diff(db))) if len(db) > 1 else 0.0,
        math.log(energy[40:].sum() / energy[:40].sum()),
        math.log(energy[:5].sum() / energy[5:].sum()),
        np.mean(db < hi - 18),
        np.mean(np.abs(frames) > 0.99),
    ]
    return [float(v) for v in features]


def logit(p: float) -> float:
    p = max(0.0001, min(0.9999, p))
    return math.log(p / (1 - p))


def token_features(h: Hypothesis) -> list[list[float]]:
    """Word is the common emitted unit. Do not compare raw subword probabilities across models."""
    scores = [logit(w.confidence) for w in h.words]
    result = []
    for i, w in enumerate(h.words):
        prev = h.words[i - 1] if i else None
        duration = w.end - w.start
        chars = len(key(w.text))
        result.append(
            [
                scores[i],
                1 - w.confidence,
                scores[max(i - 1, 0)],
                scores[min(i + 1, len(scores) - 1)],
                float(i == 0),
                float(i == len(scores) - 1),
                math.log1p(chars),
                duration,
                duration / max(1, chars),
                w.start - prev.end if prev else w.start,
                float(any(c.isdigit() for c in w.text)),
                float("loop" in w.flags),
            ]
        )
    return result


def window_features(h: Hypothesis, seconds: float, signal: list[float]) -> list[float]:
    scores = [w.confidence for w in h.words] or [0.0]
    n = len(h.words)
    gaps = [b.start - a.end for a, b in zip(h.words, h.words[1:])]
    return [
        math.log1p(seconds),
        n / max(seconds, 0.1),
        min(scores),
        float(np.mean(scores)),
        float(np.std(scores)),
        sum(1 - s for s in scores),
        max(gaps, default=0),
        float(any("loop" in w.flags for w in h.words)),
        *signal,
    ]


def linear(model: dict, features: list[float]) -> float:
    # Bound extrapolation outside the training domain.
    z = (np.asarray(features) - model["mean"]) / model["scale"]
    return float(np.clip(z, -4, 4) @ model["coef"] + model["bias"])


def probability(model: dict, features: list[float]) -> float:
    z = linear(model, features)
    bias, slope = model["platt"]
    return 1 / (1 + math.exp(-max(-30, min(30, bias + slope * z))))


def estimate(h: Hypothesis, seconds: float, signal: list[float], params: dict) -> dict:
    model = params[h.source.split("/")[0]]
    features = window_features(h, seconds, signal)
    return {
        "recoverable": linear(params["rescue"], features) if h.source.startswith("tiny") else 0.0,
        "word_error": [probability(model["word"], f) for f in token_features(h)],
        "any_error": probability(model["segment"], features),
        "expected_edits": max(0.0, linear(model["edits"], features)),
    }


@dataclass(frozen=True)
class Quote:
    seconds: float
    tiny: float
    parakeet: float
    gain: float


def quote(seconds: float, signal: list[float], params: dict) -> Quote:
    def cost(name):
        fixed, rate = params[name]["cost"]
        return max(0.001, fixed + rate * seconds)

    gain = linear(params["gain"], [math.log1p(seconds), *signal]) * seconds
    return Quote(seconds, cost("tiny"), cost("parakeet"), max(0.0, gain))


def allocate(costs: list[float], benefits: list[float], budget: float) -> set[int]:
    """Density greedy with best singleton safeguard for indivisible windows."""
    feasible = [i for i, c in enumerate(costs) if 0 < c <= budget and benefits[i] > 0]
    if not feasible:
        return set()
    order = sorted(feasible, key=lambda i: benefits[i] / costs[i], reverse=True)
    used = 0.0
    chosen = set()
    for i in order:
        if used + costs[i] <= budget + 1e-10:
            chosen.add(i)
            used += costs[i]
    best = max(order, key=lambda i: benefits[i])
    if benefits[best] > sum(benefits[i] for i in chosen):
        return {best}
    return chosen


def plan(quotes: list[Quote], effort: float, reserve: float = 0.0) -> tuple[list[str], float, float]:
    """Price only upgrades from the least-cost model. Return first passes, ceiling and balance."""
    diff = [max(0.0, q.parakeet - q.tiny) for q in quotes]
    minimum = sum(min(q.tiny, q.parakeet) for q in quotes)
    extra = effort * sum(diff)
    first = allocate(diff, [q.gain for q in quotes], extra * (1 - reserve))
    names = [
        "parakeet" if d == 0 or i in first or (effort == 1 and reserve == 0) else "tiny"
        for i, d in enumerate(diff)
    ]
    remaining = max(0.0, extra - sum(d for n, d in zip(names, diff) if n == "parakeet"))
    return names, minimum + extra, remaining


def rescue(quotes: list[Quote], names: list[str], risks: list[dict], balance: float) -> set[int]:
    """A re-decode must pay full expert cost. Estimate recoverable errors from first-pass evidence."""
    gains = []
    for q, n, r in zip(quotes, names, risks, strict=True):
        if n == "parakeet":
            gains.append(0.0)
        else:
            gains.append(r["recoverable"])
    return allocate([q.parakeet for q in quotes], gains, balance)
