"""Fit the optional error heads exclusively on previously examined 0.2 evidence."""

from __future__ import annotations

import argparse
import json
import tempfile
from array import array
from pathlib import Path

from syllabraid import audio
from syllabraid_proof.formats import parse
from syllabraid_proof.risk import features, pcm_levels

from ..learn import fit
from ..metrics import normalize
from ..run import noisy
from .labels import labels


def train(root: Path):
    rows = [json.loads(line) for line in (root / "panel.jsonl").read_text().splitlines()]
    if len(rows) != 1400 or {r["part"] for r in rows} != {"fit", "cal", "test"}:
        raise ValueError("Expected the 0.2 development archive")
    for key in ("speaker", "id"):
        if {i[key] for i in rows if i["part"] == "test"} & {
            i[key] for i in rows if i["part"] != "test"
        }:
            raise ValueError("Calibration overlap")
    sets = [[], []]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "source.wav"
        for i, r in enumerate(rows):
            data = json.loads((root / "evidence" / (r["id"] + ".json")).read_bytes())
            if data["id"] != r["id"] or data["snr"] != r["snr"]:
                raise ValueError("Evidence mismatch")
            audio.convert(Path(r["audio"]), p)
            raw = audio.pcm(p)
            if r["snr"] is not None:
                raw = noisy(raw, r["snr"], r["id"])
            levels = pcm_levels(array("h", raw.tobytes()), audio.RATE)
            del raw
            for model in ("tiny", "parakeet"):
                words = parse(data["runs"][model]["h"]["words"])
                if not words:
                    continue
                y = labels(normalize(r["text"]).split(), words, data["duration"])
                sets[int(r["part"] != "test")].extend(zip(features(words, levels), y, strict=True))
            if i % 200 == 0:
                print("0.2 sources", i, flush=True)
    profile = {"version": "pooled-en-v1", "fit_anchors": len(sets[0]), "cal_anchors": len(sets[1])}
    dels = [y["delete"] for _, y in sets[0] if y["delete"]]
    profile["multiplicity"] = sum(dels) / len(dels)
    for name, end in [("text", -4), ("wav", None)]:
        heads = {}
        for task in ["emitted", "insertion", "deletion"]:

            def examples(rows, task=task, end=end):
                feats = []
                outcomes = []
                for x, y in rows:
                    emitted = bool(y["sub"] + y["ins"])
                    if task == "insertion" and not emitted:
                        continue
                    z = {
                        "emitted": emitted,
                        "insertion": bool(y["ins"]),
                        "deletion": bool(y["delete"]),
                    }[task]
                    feats.append(x[:end])
                    outcomes.append(int(z))
                return feats, outcomes

            heads[task] = fit(*examples(sets[0]), cal=examples(sets[1]))
        profile[name] = heads
    return profile


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path, default=Path("syllabraid_proof/profile.json"))
    a = p.parse_args()
    profile = train(a.root)
    a.out.write_text(json.dumps(profile, indent=2, allow_nan=False) + "\n")
    print(profile["fit_anchors"], profile["cal_anchors"], profile["multiplicity"])
