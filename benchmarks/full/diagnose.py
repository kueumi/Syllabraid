"""Post hoc label concentration check. Uses frozen decisions without creating new queues."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from syllabraid.engine import read
from syllabraid_proof.intervals import covered, grid

from ..proof.labels import labels
from .capture import MANIFEST, MODELS
from .study import OUT, transcript


def diagnose(root):
    rows = []
    for uid, spec in read(MANIFEST).items():
        ref, _ = transcript(root / "downloads", spec["reference"])
        for model in MODELS:
            run = read(root / f"{uid}-{model}.plans")
            words = run["docs"]["text"]["words"]
            duration = run["meta"]["seconds"]
            truth = labels(ref, words, duration)
            spans = grid(words, duration)
            row = {"id": uid, "model": model}
            for policy in ["total", "lowest", "text", "exact", "raw", "switch"]:
                ix = (
                    range(len(words))
                    if policy == "total"
                    else covered(spans, run["schedules"]["5"][policy]["blocks"])
                )
                deletes = [truth[i]["delete"] for i in ix]
                row[policy] = {
                    "positions": len(ix),
                    "shorter_than_50ms": sum(words[i]["end"] - words[i]["start"] < 0.05 for i in ix),
                    "deletion_anchors": sum(d > 0 for d in deletes),
                    "max_deletions_at_one_anchor": max(deletes, default=0),
                    "deletions": sum(deletes),
                    "anchors_with_an_edit": sum(
                        bool(truth[i]["sub"] + truth[i]["ins"] + truth[i]["delete"]) for i in ix
                    ),
                }
            rows.append(row)
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, default=OUT / "concentration.json")
    a = p.parse_args()
    a.out.write_text(json.dumps(diagnose(a.root), indent=2) + "\n", encoding="utf8")
