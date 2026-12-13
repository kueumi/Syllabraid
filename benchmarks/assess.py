"""Replay routing on fixed evidence. Only per-record numerical measurements are exported."""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

from syllabraid import routing as rt
from syllabraid.config import render
from syllabraid.consensus import reconcile, retry

from .learn import records
from .metrics import errors


def policies(quotes, risks):
    n = len(quotes)
    yield "tiny", ["tiny"] * n
    yield "parakeet", ["parakeet"] * n
    for effort in [0, 0.25, 0.5, 0.75, 1]:
        names, _cap, _remaining = rt.plan(quotes, effort)
        yield f"route{int(effort * 100)}", names
        if effort == 0.5:
            by_duration = [replace(q, gain=q.seconds) for q in quotes]
            yield "duration", rt.plan(by_duration, effort)[0]
            for fraction, name in [(0.5, "hybrid_local"), (1.0, "post")]:
                first, _cap, balance = rt.plan(quotes, effort, fraction)
                upgrades = rt.rescue(quotes, first, risks, balance)
                yield name, ["both" if i in upgrades else m for i, m in enumerate(first)]


def replay(rows, params):
    quotes = [rt.quote(r["duration"], r["signal"], params) for r in rows]
    records_out = []
    for r, q in zip(rows, quotes):
        output = {key: r[key] for key in ["id", "speaker", "split", "snr", "duration", "peak"]}
        output["predicted"] = [q.tiny, q.parakeet, q.gain]
        for k, d in r["runs"].items():
            h = d["hyp"]
            risk = rt.estimate(h, q.seconds, r["signal"], params)
            out = {key: d[key] for key in ("we", "ce", "elapsed", "cpu", "rss")}
            out["raw"] = [round(1 - w.confidence, 6) for w in h.words]
            out["labels"] = d["labels"]
            out["p"] = [round(v, 6) for v in risk["word_error"]]
            out["segment"] = risk["any_error"]
            out["recoverable"] = risk["recoverable"]
            output[k] = out
        a, b = [r["runs"][n]["hyp"] for n in ("tiny", "parakeet")]
        pair = errors(r["text"], render(reconcile([a, b])[0]))
        output["nw"], output["nc"] = pair["nw"], pair["nc"]
        output["pair"] = {"we": pair["we"], "ce": pair["ce"]}
        output["picks"] = {"always_pair": "pair", "old_gate": "pair" if retry(a, 0.78) else "tiny"}
        records_out.append(output)
    # Independent utterances are treated as windows of one job for resource allocation.
    for name, picks in policies(quotes, [r["tiny"] for r in records_out]):
        for r, pick in zip(records_out, picks, strict=True):
            r["picks"][name] = pick
    return records_out


def series(rows, name):
    out = []
    for r in rows:
        pick = r["picks"][name]
        active = ["tiny", "parakeet"] if pick in ("pair", "both") else [pick]
        final = "parakeet" if pick == "both" else pick
        record = {k: r[k] for k in ("id", "speaker", "snr", "nw", "nc", "duration", "split")}
        record.update(
            we=r[final]["we"],
            ce=r[final]["ce"],
            passes=len(active),
            cpu=sum(r[n]["cpu"] for n in active),
            elapsed=sum(r[n]["elapsed"] for n in active),
        )
        out.append(record)
    return out


def reliability(rows, model, level, raw=False):
    pairs = []
    for r in rows:
        data = r[model] if model in ("tiny", "parakeet") else r[r["picks"][model]]
        if level == "word":
            pairs.extend(zip(data["raw" if raw else "p"], data["labels"], strict=True))
        else:
            score = 1 - math.prod(1 - x for x in data["raw"]) if raw else data["segment"]
            pairs.append((score, int(data["we"] > 0)))
    bins = [[0, 0.0, 0] for _ in range(10)]
    for p, y in pairs:
        b = bins[min(9, int(p * 10))]
        b[0] += 1
        b[1] += p
        b[2] += y
    # Fixed cost ratio 4:1 for missing an error versus spending time on a false alarm.
    tp = sum(y for p, y in pairs if p >= 0.2)
    positive = sum(1 for p, y in pairs if p >= 0.2)
    actual = sum(y for p, y in pairs)
    ranked = sorted(pairs, key=lambda t: -t[0])
    return {
        "n": len(pairs),
        "errors": actual,
        "flagged": positive,
        "precision": tp / max(1, positive),
        "recall": tp / max(1, actual),
        "ece": sum(abs(b[1] - b[2]) for b in bins) / len(pairs),
        "brier": sum((p - y) ** 2 for p, y in pairs) / len(pairs),
        "top10": sum(y for _, y in ranked[: math.ceil(0.1 * len(pairs))]) / max(1, actual),
        "bins": bins,
    }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    part = sys.argv[2]
    result = replay(list(records(root, part)), rt.profile())
    for r in result:
        print(json.dumps(r, separators=(",", ":"), allow_nan=False))
