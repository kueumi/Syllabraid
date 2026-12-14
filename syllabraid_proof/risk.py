"""Portable local evidence. Training is isolated in benchmarks.proof.learn."""

from __future__ import annotations

import math
import sys
import unicodedata
import wave
from array import array
from collections import Counter
from pathlib import Path

# Fixed salience proxy, defined in advance. Domain dictionaries can extend it in the app.
TERMS = frozenset(
    [
        "zero",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "eleven",
        "twelve",
        "hundred",
        "thousand",
        "million",
        "billion",
        "percent",
        "percentage",
        "point",
        "minus",
        "plus",
        "equals",
        "negative",
        "positive",
        "never",
        "no",
        "cannot",
        "cant",
        "dont",
        "wont",
        "doesnt",
        "not",
        "nothing",
        "none",
        "without",
        "except",
        "only",
        "more",
        "less",
        "maximum",
        "minimum",
        "increase",
        "decrease",
        "must",
        "should",
        "true",
        "false",
        "null",
        "if",
        "unless",
        "before",
        "after",
        "left",
        "right",
        "above",
        "below",
        "greater",
        "smaller",
        "divide",
        "multiply",
        "times",
        "power",
        "square",
        "root",
        "exponent",
        "decimal",
        "integer",
        "double",
        "half",
        "fraction",
        "factor",
        "sum",
        "matrix",
        "matrices",
        "coordinate",
        "coordinates",
        "axis",
        "axes",
        "angle",
        "perpendicular",
        "derivative",
        "integral",
        "function",
        "variable",
        "vector",
        "vectors",
        "scalar",
        "graph",
        "slope",
        "theorem",
        "proof",
        "induction",
        "proposition",
        "assume",
        "implies",
        "assumption",
        "contradiction",
        "predicate",
        "logical",
        "logic",
        "equivalent",
        "set",
        "subset",
        "probability",
        "equation",
        "constant",
        "complex",
        "real",
        "linear",
        "log",
        "logarithm",
        "algorithm",
        "algorithms",
        "memory",
        "stack",
        "hash",
        "key",
        "data",
        "computer",
        "program",
        "code",
        "list",
        "order",
        "sorted",
        "node",
        "tree",
        "array",
        "loop",
        "search",
        "time",
        "space",
        "complexity",
        "runtime",
        "binary",
        "recursive",
        "recursion",
        "number",
        "index",
        "step",
        "science",
        "experiment",
        "evidence",
        "model",
        "climate",
        "energy",
        "mass",
        "gravity",
        "light",
        "speed",
        "distance",
        "temperature",
        "degree",
        "degrees",
        "seconds",
        "second",
        "minute",
        "hour",
        "meter",
        "meters",
        "miles",
        "dollar",
        "dollars",
        "grams",
        "grams",
        "kg",
        "km",
        "mm",
        "cm",
        "dna",
        "cells",
        "cell",
        "protein",
        "gene",
        "species",
    ]
)


def token(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def important(text: str) -> bool:
    return token(text) in TERMS or any(c.isdigit() for c in text)


def pcm_levels(samples: array, rate: int, channels: int = 1) -> list[float]:
    # 50 frames/s. Thin within frames for a cheap relative level estimate, not a sound meter.
    stride = max(1, rate // 2000) * channels
    width = (rate // 50) * channels
    result = []
    for i in range(0, len(samples), width):
        x = samples[i : i + width : stride]
        result.append(0.5 * math.log(1 + sum(s * s for s in x) / len(x)))
    return result


def waveform(path: str | Path) -> tuple[list[float], float]:
    levels = []
    with wave.open(str(path), "rb") as audio:
        rate = audio.getframerate()
        count = audio.getnchannels()
        if audio.getsampwidth() != 2 or count not in (1, 2) or rate % 50 or not 4000 <= rate <= 192000:
            raise ValueError("Use 16-bit mono or stereo PCM WAV, sample rate divisible by 50")
        while chunk := audio.readframes(rate * 5):
            x = array("h", chunk)
            if sys.byteorder == "big":
                x.byteswap()
            levels.extend(pcm_levels(x, rate, count))
        return levels, audio.tell() / rate


def features(words: list[dict], levels: list[float] | None = None):
    tokens = [token(w["text"]) for w in words]
    confidence = [0.5 if w["confidence"] is None else w["confidence"] for w in words]
    # Smoothed rolling bigram evidence. Bound history so short-clip training transfers.
    counts = Counter()
    pairs = Counter()
    for i, w in enumerate(words):
        a, b = w["start"], w["end"]
        last = words[i - 1]["end"] if i else a
        nxt = words[i + 1]["start"] if i + 1 < len(words) else b
        t = tokens[i]
        prev = tokens[i - 1] if i else ""
        c = confidence[i]
        dur = b - a
        n = len(t)
        context = math.log((1 + counts[prev]) / (1 + pairs[prev, t]))
        values = [
            c,
            math.log((c + 0.001) / (1.001 - c)),
            confidence[max(0, i - 1)],
            confidence[min(i + 1, len(words) - 1)],
            sum(confidence[max(0, i - 2) : i + 3]) / len(confidence[max(0, i - 2) : i + 3]),
            math.log1p(n),
            math.log(0.04 + dur),
            min(2, dur / max(n, 1)),
            min(2, max(-0.2, a - last)),
            min(2, max(-0.2, nxt - b)),
            float(any(x.isdigit() for x in t)),
            float(not i),
            float(i + 1 == len(words)),
            float(t in tokens[max(0, i - 3) : i]),
            context,
        ]
        counts[t] += 1
        pairs[prev, t] += 1
        if i >= 15:
            old = tokens[i - 15]
            counts[old] -= 1
            pairs[tokens[i - 16] if i > 15 else "", old] -= 1
        if levels is not None:
            l = int(a * 50)
            r = max(l + 1, math.ceil(b * 50))
            span = levels[l:r] or [0.0]
            mean = sum(span) / len(span)
            before = levels[max(0, l - 20) : l] or [mean]
            gap = levels[max(0, l - 75, int(last * 50)) : l]
            variation = math.sqrt(sum((s - mean) ** 2 for s in span) / len(span))
            values.extend(
                [mean, variation, mean - sum(before) / len(before), sum(gap) / max(1, len(gap))]
            )
        yield values


def probability(model: dict, values: list[float]) -> float:
    z = model["bias"]
    for x, mu, scale, beta in zip(values, model["mean"], model["scale"], model["coef"], strict=True):
        z += max(-4, min(4, (x - mu) / scale)) * beta
    bias, slope = model["platt"]
    return 1 / (1 + math.exp(-max(-30, min(30, bias + slope * z))))
