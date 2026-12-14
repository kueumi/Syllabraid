"""Post hoc clip counts, descriptive cluster intervals and switching-cost sensitivity."""

from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from syllabraid import review
from syllabraid.engine import read
from syllabraid_proof import analyze, plan
from syllabraid_proof.intervals import fill, grid

from .repair import records
from .report import BUDGETS, DEFAULT, NAMES, cluster_weights
from .study import cues, group_segments, seconds


def replay(root, item):
    uid = item["id"]
    raw = read(root / "decodes" / (uid + "-" + item["model"] + ".json"))
    doc = analyze(
        raw["words"], language="en", audio=root / "prepared" / (uid + ".wav"), duration=item["seconds"]
    )
    words = doc["words"]
    spans = grid(words, doc["duration"])
    groups = group_segments(words, raw["segments"])
    legacy = []
    for w in words:
        old = raw["words"][w["source_index"]]
        legacy.append(old.get("error_probability", 1 - old["confidence"]))
    result = {"id": uid, "model": item["model"]}
    for p in BUDGETS:
        budget = doc["duration"] * int(p) / 100
        ticks = math.floor(budget * 10 + 1e-7)
        chosen = {
            "v02": cues(groups, spans, legacy, ticks),
            "lowest": fill(
                spans, sorted(range(len(words)), key=lambda i: words[i]["confidence"]), ticks
            ),
        }
        for k, method in [("proposed", "exact"), ("greedy", "greedy")]:
            chosen[k] = [
                (round(c["start"] * 10), round(c["end"] * 10))
                for c in plan(doc, budget, method=method)["queue"]
            ]
        for k, blocks in chosen.items():
            if seconds(blocks) != item["budgets"][p][k]["ticks"]:
                raise ValueError("Playback changed")
        original = review.queue(raw["words"], raw["segments"], budget)
        result[p] = {
            **{k: len(v) for k, v in chosen.items()},
            "original": len(original),
            "chronological": 1,
        }
    return result


def report(out, rows, clips):
    if any((r["id"], r["model"]) != (c["id"], c["model"]) for r, c in zip(rows, clips, strict=True)):
        raise ValueError("Unpaired evidence")
    boot = cluster_weights(rows)
    lines = [
        "# What if switching clips takes time?",
        "",
        "Exploratory replay of the original selections using [repaired references](PROOF-REPAIRED.md). No reranking. Count each merged playback block as one start. The original 0.2 row uses its own cue count and unpadded intervals. Chronological playback uses one start per recording.",
        "",
        "For an assumed overhead of s seconds per start, the modeled yield is 60 × covered edits / (playback seconds + s × starts). This is a sensitivity check. It assumes perfect identification and excludes typing, pauses, manual replays and review outside the queue. No human timings were collected. The costs below are hypothetical, including zero. All counts sum 100 transcripts.",
        "",
        "## Potential reference edits per modeled minute",
        "",
        "| Budget | Method | Edits | Playback s | Starts | s / clip | 0 s overhead | 1 s | 2 s | 5 s |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    names = ["chronological", "lowest", "greedy", "v02", "original", "proposed"]
    for p in BUDGETS:
        for name in names:
            edits = sum(r["budgets"][p][name]["found"] for r in rows)
            sec = sum(r["budgets"][p][name]["ticks"] for r in rows) / 10
            starts = sum(c[p][name] for c in clips)
            rates = " | ".join(f"{60 * edits / (sec + s * starts):.2f}" for s in (0, 1, 2, 5))
            lines.append(
                f"| {p}% | {NAMES[name]} | {edits} | {sec:.1f} | {starts} | {sec / starts:.2f} | {rates} |"
            )
    lines.extend(
        [
            "",
            "## Uncertainty for pooled metrics",
            "",
            "Pooled rates in percent with 95% percentile intervals. Resample complete source groups with the same 10,000 paired draws as the main study and recompute each ratio of sums. WER* is residual simulated WER. Importance uses the fixed proxy. Intervals describe this sample only.",
            "",
            "| Budget | Method | Micro recall | Anchor precision | WER* | Priority recall |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )

    def estimate(x, y):
        lo, hi = np.percentile(100 * (boot @ x) / (boot @ y), [2.5, 97.5])
        return f"{100 * x.sum() / y.sum():.2f} [{lo:.2f}, {hi:.2f}]"

    ref = np.array([r["ref"] for r in rows])
    total = np.array([r["total"]["found"] for r in rows])
    important = np.array([r["total"]["salient"] for r in rows])
    for p in BUDGETS:
        for name in NAMES:
            found, hits, n, salient = np.array(
                [[r["budgets"][p][name][k] for k in ("found", "hits", "n", "salient")] for r in rows]
            ).T
            vals = [
                estimate(found, total),
                estimate(hits, n),
                estimate(total - found, ref),
                estimate(salient, important),
            ]
            lines.append(f"| {p}% | {NAMES[name]} | " + " | ".join(vals) + " |")
    out.mkdir(exist_ok=True, parents=True)
    (out / "PROOF-EFFORT.md").write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replay", type=Path)
    p.add_argument("--records", type=Path, default=DEFAULT)
    p.add_argument("--out", type=Path, default=Path("docs"))
    a = p.parse_args()
    _, panel = records(a.records)
    path = a.records / "clips.jsonl"
    if a.replay:
        with ProcessPoolExecutor(max_workers=3) as pool:
            saved = list(pool.map(partial(replay, a.replay), panel))
        path.write_text(
            "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in saved), encoding="utf8"
        )
    report(a.out, panel, [json.loads(line) for line in path.read_text().splitlines()])
