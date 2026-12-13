"""Beta-smoothed word reliability conditional on decoder and score bin."""

import json
import sys
from collections import defaultdict

from rapidfuzz.distance import Levenshtein

from syllabraid.config import Hypothesis, Word, render
from syllabraid.consensus import CALIBRATION, align, key, mark, reconcile

from .metrics import errors, normalize


def fit(rows):
    counts = defaultdict(lambda: [[0, 0] for _ in range(5)])
    for row in rows:
        if not row["split"].startswith("dev"):
            raise ValueError("Use development data only")
        for h in row["candidates"]:
            words = h["words"]
            hyp = [normalize(w["text"]) for w in words]
            matched = set()
            for op, _, __, i, j in Levenshtein.opcodes(normalize(row["text"]).split(), hyp):
                if op == "equal":
                    matched.update(range(i, j))
            for i, w in enumerate(words):
                bucket = sum(w["confidence"] >= e for e in [0.35, 0.65, 0.85, 0.95])
                c = counts[h["source"]][bucket]
                c[0] += i in matched
                c[1] += 1
    return {n: [round((a + 2) / (b + 4), 5) for a, b in bins] for n, bins in counts.items()}


def fit_pair(rows):
    counts = defaultdict(lambda: [[0, 0] for _ in range(4)])
    for row in rows:
        hs = [[Word(**w) for w in h["words"]] for h in row["candidates"][:2]]
        pairs = align(*hs)
        for k, h in enumerate(row["candidates"][:2]):
            hyp = [normalize(w.text) for w in hs[k]]
            matched = set()
            for op, _, __, i, j in Levenshtein.opcodes(normalize(row["text"]).split(), hyp):
                if op == "equal":
                    matched.update(range(i, j))
            for a, b in pairs:
                i = (a, b)[k]
                if (
                    i is None
                    or a is not None
                    and b is not None
                    and key(hs[0][a].text) == key(hs[1][b].text)
                ):
                    continue
                bucket = sum(hs[k][i].confidence >= e for e in [0.35, 0.65, 0.85])
                cell = counts[h["source"]][bucket]
                cell[0] += i in matched
                cell[1] += 1

    # Pool adjacent violators to keep reliability monotone in the raw score.
    from scipy.optimize import isotonic_regression

    result = {}
    for name, bins in counts.items():
        fit = isotonic_regression(
            [(a + 1) / (b + 2) for a, b in bins], weights=[b + 2 for a, b in bins]
        )
        probs = fit.x.round(5).tolist()
        result["paired:" + name] = probs + [probs[-1]]
    return result


def evaluate(rows):
    sums = [0] * 5
    for row in rows:
        hs = [Hypothesis(h["source"], [Word(**w) for w in h["words"]]) for h in row["candidates"]]
        for h in hs:
            mark(h, 0.78)
        texts = [render(h.words) for h in hs] + [render(reconcile([hs[0], h])[0]) for h in hs[1:]]
        for i, text in enumerate(texts):
            sums[i] += errors(row["text"], text)["we"]
    print("Development errors (beam5, Parakeet, greedy, pair, dual beam):", sums, file=sys.stderr)


if __name__ == "__main__":
    rows = [json.loads(line) for line in sys.stdin]
    CALIBRATION.clear()
    evaluate(rows)
    CALIBRATION.update(fit(rows))
    CALIBRATION.update(fit_pair(rows))
    evaluate(rows)
    print(json.dumps(CALIBRATION, indent=2))
