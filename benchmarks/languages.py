"""Additional public evaluation clips. Never apply the English policy to multilingual speakers."""

import json
import sys
from pathlib import Path

from syllabraid.config import Hypothesis, Word, render
from syllabraid.consensus import mark, reconcile

from .fleurs import build
from .metrics import errors


def panels(data, work):
    from .earnings import build as financial

    for name in ("languages", "calls"):
        folder = work / name
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "panel.jsonl").open("w", encoding="utf8") as f:

            def save(row, f=f):
                row.update(part="test", snr=None)
                print(json.dumps(row), file=f)

            if name == "languages":
                for locale in ["fr_fr", "es_419"]:
                    for row in list(build(data, locale, 40))[10:]:
                        save(row)
            else:
                for row in financial(data / "earn.parquet", 8, 4):
                    save(row)


def multilingual(root):
    for line in (root / "panel.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        result = json.loads((root / "evidence" / (row["id"] + ".json")).read_text(encoding="utf8"))
        assert result["language"] == row["language"] and result["id"] == row["id"]
        out = {k: result[k] for k in ("id", "duration", "peak", "language")}
        hyps = []
        for m in ("tiny", "parakeet"):
            d = result["runs"][m]
            h = d["h"]
            hyp = Hypothesis(h["source"], [Word(**w) for w in h["words"]], h["language"])
            mark(hyp, 0.78)
            hyps.append(hyp)
            metrics = errors(row["text"], render(hyp.words))
            out[m] = {k: d[k] for k in ("elapsed", "cpu", "rss")} | {
                k: metrics[k] for k in ("we", "ce")
            }
        pair = errors(row["text"], render(reconcile(hyps)[0]))
        out["nw"], out["nc"] = pair.pop("nw"), pair.pop("nc")
        out["pair"] = pair
        out["picks"] = {"tiny": "tiny", "parakeet": "parakeet", "always_pair": "pair"}
        yield out


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        panels(Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1] == "score":
        for r in multilingual(Path(sys.argv[2])):
            print(json.dumps(r))
    else:
        raise SystemExit("Use prepare DATA RUNS or score RUNS/languages")
