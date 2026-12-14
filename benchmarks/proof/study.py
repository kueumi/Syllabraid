"""Apply the frozen review panel. Output contains numbers, source IDs and no transcript text."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import random
import re
import time
from pathlib import Path
from statistics import mean

from rapidfuzz.distance import Levenshtein

from syllabraid import review
from syllabraid.engine import read
from syllabraid_proof import analyze, parse, plan
from syllabraid_proof.api import disagreement, weights
from syllabraid_proof.intervals import covered, fill, grid, optimize

from ..metrics import normalize
from .labels import labels, sequence

BUDGETS = (1, 2, 5, 10, 20)
MODELS = ("tiny", "parakeet")
OUT = Path("benchmarks/results-v03")
RANDOM_DRAWS = 10


def prefix(ref: list[str], hyps: list[list[str]]) -> list[str]:
    """Exact shared minimum. Length difference lower bounds both edit distances."""
    midpoint = sum(map(len, hyps)) // 2

    def cost(k):
        return sum(Levenshtein.distance(ref[:k], h) for h in hyps)

    upper = cost(midpoint)
    low = max(0, (sum(map(len, hyps)) - upper) // 2)
    high = min(len(ref), (sum(map(len, hyps)) + upper) // 2)
    cut = min(range(low, high + 1), key=lambda k: (cost(k), abs(k - midpoint), k))
    return ref[:cut]


def reference(record, streams):
    text = re.sub(
        r"(?i)\[(?:[^\[\]]{1,80})\]|<(?:unk|sil|noise|laugh|vocalized-noise)>|\((?:laughter|music|applause)\)",
        " ",
        record["text"],
    )
    ref = normalize(text).split()
    if record["bounded"]:
        return ref
    return prefix(ref, [sequence(words)[0] for words in streams])


def group_segments(words, segments):
    groups = []
    first = 0
    for seg in segments:
        last = first
        while last < len(words) and words[last]["source_index"] <= seg["last"]:
            last += 1
        if last > first:
            groups.append((first, last - 1))
        first = last
    if first != len(words) or len(groups) != len(segments):
        raise ValueError("Cue/word mismatch")
    return groups


def cues(groups, spans, scores, cap):
    intervals = [(spans[i][0], spans[j][1]) for i, j in groups]
    gain = [sum(scores[i : j + 1]) for i, j in groups]
    valid = [k for k, (a, b) in enumerate(intervals) if gain[k] > 0 and b - a <= cap]
    order = sorted(valid, key=lambda k: -gain[k] / (intervals[k][1] - intervals[k][0]))
    blocks = fill(intervals, order, cap)
    if order:
        best = max(order, key=gain.__getitem__)
        if gain[best] > sum(gain[k] for k in covered(intervals, blocks)):
            blocks = [intervals[best]]
    return blocks


def stats(y, indices, ticks, benefits):
    rows = [y[i] for i in indices]
    return {
        "n": len(indices),
        "ticks": ticks,
        "hits": sum(benefits[i] > 0 for i in indices),
        "found": sum(benefits[i] for i in indices),
        **{k: sum(r[k] for r in rows) for k in ["sub", "ins", "delete", "salient", "strict"]},
    }


def calibration(doc, truth):
    bins = {}
    for name in ["raw", "emitted", "substitution", "insertion", "deletion"]:
        rows = [[0, 0.0, 0, 0.0] for _ in range(10)]
        for w, r in zip(doc["words"], truth, strict=True):
            p = 1 - w["confidence"] if name == "raw" else w[name]
            if p is None:
                continue
            y = int(
                bool(
                    {
                        "raw": r["sub"] + r["ins"],
                        "emitted": r["sub"] + r["ins"],
                        "substitution": r["sub"],
                        "insertion": r["ins"],
                        "deletion": r["delete"],
                    }[name]
                )
            )
            bucket = rows[min(9, int(10 * p))]
            bucket[0] += 1
            bucket[1] += p
            bucket[2] += y
            bucket[3] += (p - y) ** 2
        bins[name] = rows
    return bins


def seconds(blocks):
    return sum(b - a for a, b in blocks)


def evaluate(item, model, ref, src, other, path):
    duration = item["seconds"]
    start = time.process_time()
    doc = analyze(src["words"], language="en", duration=duration, audio=path)
    feature_time = time.process_time() - start
    start = time.process_time()
    text = analyze(src["words"], language="en", duration=duration)
    text_time = time.process_time() - start
    words = doc["words"]
    groups = group_segments(words, src["segments"])
    spans = grid(words, duration)
    n = len(words)
    truth = labels(ref, words, duration)
    benefits = [r["sub"] + r["ins"] + r["delete"] for r in truth]
    if sum(benefits) != Levenshtein.distance(ref, sequence(words)[0]):
        raise ValueError("Inconsistent labels")
    raw = [1 - w["confidence"] for w in words]
    fitted = weights(doc)
    emitted = [w["emitted"] if w["emitted"] is not None else u for w, u in zip(words, raw, strict=True)]
    legacy = []
    for w in words:
        old = src["words"][w["source_index"]]
        legacy.append(old.get("error_probability", 1 - old["confidence"]))
    disputed = [x is not None for x in disagreement(words, other)]
    rng = random.Random(int(hashlib.sha256((item["id"] + model + "31003").encode()).hexdigest(), 16))
    random_orders = [rng.sample(range(n), n) for _ in range(RANDOM_DRAWS)]
    out = {
        **item,
        "model": model,
        "ref": len(ref),
        "time": {
            "asr_cpu": src["cpu"],
            "asr_wall": src["elapsed"],
            "features": feature_time,
            "text": text_time,
        },
        "total": stats(truth, range(n), 0, benefits),
        "bins": calibration(doc, truth),
        "budgets": {},
    }
    for pct in BUDGETS:
        budget = duration * pct / 100
        cap = math.floor(budget * 10 + 1e-7)
        rows = {}

        def record(blocks, cap=cap):
            if seconds(blocks) > cap:
                raise ValueError("Over budget")
            return stats(truth, covered(spans, blocks), seconds(blocks), benefits)

        # Chronological playback includes leading silence.
        rows["chronological"] = record([(0, cap)])
        draws = [record(fill(spans, order, cap)) for order in random_orders]
        rows["random"] = {k: mean(row[k] for row in draws) for k in draws[0]}
        rows["lowest"] = record(fill(spans, sorted(range(n), key=lambda i: -raw[i]), cap))
        rows["disagreement"] = record(
            fill(spans, sorted(range(n), key=lambda i: (not disputed[i], -raw[i])), cap)
        )
        rows["native_cues"] = record(cues(groups, spans, raw, cap))
        rows["v02"] = record(cues(groups, spans, legacy, cap))
        original = review.queue(src["words"], src["segments"], budget)
        heard = [j for d in original for j in range(groups[d["index"]][0], groups[d["index"]][1] + 1)]
        rows["original"] = stats(
            truth, heard, round(sum(e["seconds"] for e in original) * 10, 4), benefits
        )
        for name, method in [("greedy", "greedy"), ("proposed", "exact")]:
            start = time.process_time()
            result = plan(doc, budget, method=method)
            out["time"][f"{pct}-{name}"] = time.process_time() - start
            blocks = sorted((round(r["start"] * 10), round(r["end"] * 10)) for r in result["queue"])
            rows[name] = record(blocks)
            if set(covered(spans, blocks)) != {i for r in result["queue"] for i in r["indices"]}:
                raise ValueError("Review mismatch")
        for name, scores in [
            ("raw_dp", raw),
            ("emitted", emitted),
            ("text", weights(text)),
            ("salience", weights(doc, importance=1)),
            ("dual", [v * (1 + d) for v, d in zip(fitted, disputed, strict=True)]),
            ("oracle", benefits),
        ]:
            blocks, _ = optimize(spans, scores, cap, method="exact")
            rows[name] = record(blocks)
        if any(v["found"] > rows["oracle"]["found"] + 1e-7 for k, v in rows.items() if k != "original"):
            raise ValueError("Oracle bound violated")
        out["budgets"][str(pct)] = rows
    return out


def score(root, item):
    uid = item["id"]
    base = root / "prepared" / uid
    sources = [read(root / "decodes" / f"{uid}-{m}.json") for m in MODELS]
    if any(d["audio_sha256"] != item["audio_sha256"] for d in sources):
        raise ValueError("Mismatched audio")
    streams = [parse(s["words"]) for s in sources]
    ref = reference(read(base.with_suffix(".json")), streams)
    return [
        evaluate(item, m, ref, sources[j], streams[1 - j], base.with_suffix(".wav"))
        for j, m in enumerate(MODELS)
    ]


def run(root, out, workers):
    from concurrent.futures import ProcessPoolExecutor
    from functools import partial

    panel = read(root / "panel.json")
    if len(panel) != 50 or len({r["audio_sha256"] for r in panel}) != 50:
        raise ValueError("Panel mismatch")
    out.mkdir(exist_ok=True, parents=True)
    temp = out / "records.tmp"
    with (
        ProcessPoolExecutor(max_workers=workers) as pool,
        temp.open("wb") as binary,
        gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0) as f,
    ):
        for i, rows in enumerate(pool.map(partial(score, root), panel)):
            for row in rows:
                f.write((json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode())
            print(i + 1, "scored", flush=True)
    temp.replace(out / "records.jsonl.gz")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--workers", type=int, default=1)
    a = p.parse_args()
    run(a.root, a.out, a.workers)
