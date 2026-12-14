"""Separate post hoc audit of untimed calls. Never overwrites the frozen endpoint."""

from __future__ import annotations

import argparse
import csv
import gzip
import json
from pathlib import Path

from syllabraid.engine import read
from syllabraid_proof import parse

from .report import BUDGETS, DEFAULT, NAMES, build, interval, summarize
from .study import MODELS, evaluate, reference


def contiguous(path: Path):
    tokens = []
    missing = 0
    with path.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f, delimiter="|"):
            if row["ts"] and float(row["ts"]) >= 300:
                break
            missing += int(not row["ts"])
            tokens.append(row["token"])
    return " ".join(tokens), missing


def remeasure(root: Path, out: Path):
    items = [r for r in read(root / "panel.json") if r["category"] == "call"]
    if len(items) != 4:
        raise ValueError("Expected four calls")
    replacement = []
    for item in items:
        uid = item["id"]
        raw, count = contiguous(root / "downloads" / (uid.removeprefix("call-") + ".nlp"))
        ref = reference({"text": raw, "bounded": True}, [])
        src = [read(root / "decodes" / f"{uid}-{m}.json") for m in MODELS]
        if any(d["audio_sha256"] != item["audio_sha256"] for d in src):
            raise ValueError("Audio mismatch")
        for j, model in enumerate(MODELS):
            row = evaluate(
                item, model, ref, src[j], parse(src[1 - j]["words"]), root / "prepared" / (uid + ".wav")
            )
            replacement.append({**row, "restored": count})
    blob = "".join(json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n" for r in replacement)
    (out / "contiguous-calls.jsonl.gz").write_bytes(gzip.compress(blob.encode(), mtime=0))


def records(folder: Path):
    def load(name):
        with gzip.open(folder / name, "rt", encoding="utf8") as f:
            return [json.loads(s) for s in f]

    initial = load("records.jsonl.gz")
    call = {(r["id"], r["model"]): r for r in load("contiguous-calls.jsonl.gz")}
    if set(call) != {(r["id"], r["model"]) for r in initial if r["category"] == "call"}:
        raise ValueError("Different sources")
    revised = []
    for row in initial:
        if row["category"] != "call":
            revised.append(row)
            continue
        rec = call[row["id"], row["model"]]
        if rec["audio_sha256"] != row["audio_sha256"]:
            raise ValueError("Paired audio changed")
        for pct in BUDGETS:
            for name in NAMES:
                if name == "oracle":
                    continue
                for key in ["n", "ticks"]:
                    if rec["budgets"][pct][name][key] != row["budgets"][pct][name][key]:
                        raise ValueError("Changed playback")
        revised.append(rec)
    return initial, revised


def report(folder: Path, dest: Path):
    import tempfile

    old, new = records(folder)
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        build(new, root)
        tables = (root / "PROOF-TABLES.md").read_text(encoding="utf8")
        tables = tables[tables.index("## Paired") :].replace("## Paired", "## Revised paired", 1)
    lines = [
        "# Sensitivity analysis with contiguous call references",
        "",
        "**Post hoc reference repair.** The [frozen analysis](PROOF-TABLES.md) discarded reference words missing individual timestamps. This document includes all tokens up to the first time ≥300 s in each of the four source files. All 50 recordings remain. Recognition, risk models, playback schedules and bootstrap rules are unchanged. The oracle is recomputed. Timing rows include replays of the four rescored calls.",
        "",
        "Rebuild with `python -m benchmarks.proof.repair` using the [call records](../benchmarks/results-v03/contiguous-calls.jsonl.gz) and [original evidence](../benchmarks/results-v03/records.jsonl.gz). See the frozen report for column definitions.",
        "",
        "| Call | Restored rows | Recognizer | Before WER | After WER |",
        "|---|---:|---|---:|---:|",
    ]
    for a, b in zip(old, new, strict=True):
        if b["category"] == "call":
            lines.append(
                f"| {a['id']} | {b['restored']} | {b['model']} | {100 * a['total']['found'] / a['ref']:.2f}% | {100 * b['total']['found'] / b['ref']:.2f}% |"
            )
    lines.extend(
        [
            "",
            "## Removing the entire call stratum as a separate check",
            "",
            "All 46 other originals. 0.2 uses common context.",
            "",
            "| Budget | 0.3 | 0.2 | Δ [95% CI] |",
            "|---|---:|---:|---:|",
        ]
    )
    for pct in BUDGETS:
        m = summarize([r for r in old if r["category"] != "call"], pct)
        v = m["v02"]
        lines.append(
            f"| {pct}% | {m['proposed']['recall']:.2f} | {v['recall']:.2f} | {v['delta']:+.2f} [{interval(v, 'delta_ci')}] |"
        )
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "PROOF-REPAIRED.md").write_text("\n".join(lines) + "\n\n" + tables, encoding="utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--remeasure", type=Path, help="Private panel root. Omit to use existing numeric data."
    )
    p.add_argument("--records", type=Path, default=DEFAULT)
    p.add_argument("--out", type=Path, default=Path("docs"))
    a = p.parse_args()
    if a.remeasure:
        remeasure(a.remeasure, a.records)
    report(a.records, a.out)
