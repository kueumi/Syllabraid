"""Select reproducible transfer panels and export Turbo measurements without transcripts."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from .metrics import errors


def select_ami(path: Path, out: Path):
    import pyarrow.parquet as pq

    with path.open("rb") as fp:
        if (
            hashlib.file_digest(fp, "sha256").hexdigest()
            != "90eaf6b410dff4ab03a90af0ed6377c7e0947df55d08645382d4f5e36fd8a864"
        ):
            raise ValueError("Expected AMI SDM test shard 0 as documented")
    counts = Counter()
    out.mkdir(exist_ok=True, parents=True)
    for batch in pq.ParquetFile(path).iter_batches(batch_size=32):
        for item in batch.to_pylist():
            speaker = item["speaker_id"]
            key = (item["meeting_id"], speaker)
            seconds = item["end_time"] - item["begin_time"]
            if counts[key] >= 2 or not 2 <= seconds <= 18 or not item["text"].strip():
                continue
            uid = item["audio_id"]
            if not re.fullmatch(r"[A-Za-z0-9_]+", uid):
                raise ValueError("Unexpected AMI identifier")
            audio = out / (uid + ".wav")
            audio.write_bytes(item["audio"]["bytes"])
            counts[key] += 1
            yield {
                "id": uid,
                "audio": str(audio.resolve()),
                "speaker": speaker,
                "text": item["text"],
                "part": "test",
                "split": "ami",
                "snr": None,
            }


def select_turbo(path: Path):
    counts = Counter()
    selected = []
    for line in path.read_text(encoding="utf8").splitlines():
        r = json.loads(line)
        group = (r["split"], r["snr"])
        if r["part"] == "test" and counts[group] < 3:
            counts[group] += 1
            selected.append(r)
    yield from sorted(selected, key=lambda r: (r["split"], [None, 15, 5].index(r["snr"])))


def score_turbo(path: Path, out: Path):
    for row in select_turbo(path):
        result = json.loads((out / (row["id"] + ".json")).read_text(encoding="utf8"))
        if row["snr"] != result["snr"] or row["id"] != result["id"]:
            raise ValueError("Mismatched Turbo recording")
        d = result["runs"]["turbo"]
        stats = errors(row["text"], "".join(w["text"] for w in d["h"]["words"]))
        yield (
            {k: result[k] for k in ("id", "duration", "peak")}
            | {k: d[k] for k in ("elapsed", "cpu", "rss")}
            | stats
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=["ami", "turbo", "score"])
    p.add_argument("source", type=Path)
    p.add_argument("work", type=Path, nargs="?", default=Path("runs/turbo"))
    a = p.parse_args()
    rows = {
        "ami": lambda: select_ami(a.source, a.work),
        "turbo": lambda: select_turbo(a.source),
        "score": lambda: score_turbo(a.source, a.work),
    }[a.kind]()
    for record in rows:
        print(json.dumps(record))
