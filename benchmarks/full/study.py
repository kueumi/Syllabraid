"""Evaluate all four complete recordings. Never release audio, transcripts or private replay files."""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

from rapidfuzz.distance import Levenshtein

from syllabraid.engine import read
from syllabraid_proof.intervals import covered, grid

from ..proof.labels import labels, sequence
from ..proof.prepare import clock
from ..proof.study import calibration, reference, stats
from .capture import MANIFEST, MODELS, digest

OUT = Path("benchmarks/results-v04")
# Fixed before evaluating any decode. Only used in reference metrics, never ranking.
TECH = frozenset(
    [
        "parameter",
        "parameters",
        "parametric",
        "coordinate",
        "coordinates",
        "derivative",
        "tangent",
        "radius",
        "cosine",
        "sine",
        "angle",
        "circle",
        "ellipse",
        "cycloid",
        "parabola",
        "curve",
        "vector",
        "vectors",
        "integral",
        "equation",
        "equations",
        "axis",
        "plane",
        "velocity",
        "acceleration",
        "displacement",
        "trajectory",
        "component",
        "components",
        "horizontal",
        "vertical",
        "modulo",
        "modular",
        "gcd",
        "theorem",
        "lemma",
        "divides",
        "divisor",
        "congruent",
        "induction",
        "proof",
        "proofs",
        "remainder",
        "prime",
        "primes",
        "integer",
        "integers",
        "euclidean",
        "algorithm",
        "quotient",
        "factor",
        "multiple",
        "linear",
        "combination",
        "number",
        "numbers",
        "fraction",
        "polynomial",
        "congruence",
        "matrix",
        "variables",
        "identity",
        "substitution",
        "revenue",
        "revenues",
        "margin",
        "margins",
        "adjusted",
        "ebitda",
        "ebit",
        "amortization",
        "depreciation",
        "cash",
        "profit",
        "profits",
        "loss",
        "dividend",
        "interest",
        "currency",
        "debt",
        "equity",
        "earnings",
        "forecast",
        "billion",
        "million",
        "percent",
        "liquidity",
        "guidance",
        "operating",
        "investment",
        "capital",
        "fiscal",
        "expenses",
        "leverage",
        "impairment",
        "shareholder",
        "shareholders",
        "profitability",
        "yield",
        "quarter",
        "quarterly",
        "growth",
        "inventory",
        "tax",
        "acquisition",
        "pandemic",
    ]
)


def transcript(folder, spec):
    path = folder / spec["file"]
    if digest(path) != spec["sha256"]:
        raise ValueError("Reference digest mismatch")
    pieces = []
    times = []
    missing = 0
    if path.suffix == ".nlp":
        with path.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f, delimiter="|"):
                pieces.append(r["token"])
                if r.get("ts"):
                    times.append(float(r["ts"]))
                else:
                    missing += 1
    else:
        for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig")):
            lines = block.splitlines()
            for j, line in enumerate(lines):
                if "-->" in line:
                    a, b = line.split("-->")
                    times.extend((clock(a.strip()), clock(b.split()[0])))
                    text = re.sub("<[^>]*>", "", " ".join(lines[j + 1 :])).strip()
                    pieces.append(re.sub(r"^[A-Z][A-Z .’'\-]{1,48}:\s*", "", text))
                    break
    ref = reference({"text": " ".join(pieces), "bounded": True}, [])
    return ref, {
        "ref": len(ref),
        "untimed": missing,
        "first": min(times),
        "last": max(times),
        "tech_words": sum(w in TECH for w in ref),
    }


def technical(ref, words):
    hyp, owners = sequence(words)
    counts = [0] * len(words)
    for op, i, j, k, l in Levenshtein.opcodes(ref, hyp):
        if op == "equal":
            continue
        for n in range(max(j - i, l - k)):
            if (ref[i + n] if i + n < j else hyp[k + n]) in TECH:
                counts[owners[min(k + n if k + n < l else k, len(owners) - 1)]] += 1
    return counts


def evaluate(root, uid, model, ref, info):
    run = read(root / f"{uid}-{model}.plans")
    meta = run["meta"]
    if meta["sha"] != read(root / f"{uid}.json")["sha"]:
        raise ValueError("Different source")
    doc = run["docs"]["text"]
    words = doc["words"]
    duration = meta["seconds"]
    truth = labels(ref, words, duration)
    terms = technical(ref, words)
    benefits = [r["sub"] + r["ins"] + r["delete"] for r in truth]
    if sum(benefits) != Levenshtein.distance(ref, sequence(words)[0]):
        raise ValueError("Edit alignment failed")
    grids = {c: grid(words, duration, c) for c in (0.2, 0.4, 1.0)}

    def metrics(ix, ticks):
        return {**stats(truth, ix, ticks, benefits), "tech": sum(terms[i] for i in ix)}

    results = {}
    for p, policies in run["schedules"].items():
        result = results[p] = {}
        for key, data in policies.items():
            blocks = data.pop("blocks")
            ticks = sum(b - a for a, b in blocks)
            if ticks + len(blocks) * data["switch"] > duration * int(p) / 10 + 1e-7:
                raise ValueError("Over budget")
            ix = covered(grids[data["context"]], blocks)
            common = covered(grids[0.4], blocks)
            result[key] = {
                **data,
                **metrics(ix, ticks),
                "clips": len(blocks),
                "common": sum(benefits[i] for i in common),
            }
    return {
        **meta,
        **info,
        "total": metrics(range(len(words)), 0),
        "calibration": {k: calibration(d, truth) for k, d in run["docs"].items()},
        "results": results,
    }


def run(root, out, reuse):
    items = read(MANIFEST)
    if not reuse:
        for uid in items:
            for model in MODELS:
                subprocess.run(
                    [sys.executable, "-m", "benchmarks.full.schedule", str(root), uid, model],
                    check=True,
                )
                print(uid, model, "scheduled", flush=True)
    records = []
    for uid, source in items.items():
        ref, info = transcript(root / "downloads", source["reference"])
        for model in MODELS:
            records.append(evaluate(root, uid, model, ref, info))
    out.mkdir(parents=True, exist_ok=True)
    (out / "records.jsonl").write_text(
        "".join(json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n" for r in records),
        encoding="utf8",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--reuse", action="store_true", help="Reuse private scheduling evidence")
    args = p.parse_args()
    run(args.root, args.out, args.reuse)
