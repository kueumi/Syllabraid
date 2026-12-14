"""Prepare private 300-second excerpts. Only numerical results may be published."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import wave
from pathlib import Path

import av
import numpy as np

from syllabraid import audio, engine

from ..run import noisy

LIMIT = 300
SOURCES = Path(__file__).with_name("sources.json")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(folder: Path, offline=False):
    import httpx

    folder.mkdir(exist_ok=True, parents=True)
    for file, d in json.loads(SOURCES.read_text()).items():
        path = folder / file
        source = path
        if not path.exists():
            if offline:
                raise FileNotFoundError(file)
            source = path.with_suffix(path.suffix + ".partial")
            with httpx.stream("GET", d["url"], timeout=180, follow_redirects=True) as r:
                r.raise_for_status()
                with source.open("wb") as f:
                    for chunk in r.iter_bytes(2**20):
                        f.write(chunk)
        if digest(source) != d["sha256"]:
            raise ValueError("Source digest mismatch for " + file)
        if source != path:
            source.replace(path)


def excerpt(src):
    resample = av.AudioResampler(format="s16", layout="mono", rate=audio.RATE)
    blocks = []
    left = LIMIT * audio.RATE
    with av.open(src, options={"protocol_whitelist": "file,pipe"}) as file:
        for frame in file.decode(audio=0):
            frame.pts = None
            for item in resample.resample(frame):
                x = item.to_ndarray().reshape(-1)
                blocks.append(x[:left])
                left -= len(x)
                if left < 0:
                    return np.concatenate(blocks), False
        for item in resample.resample(None):
            blocks.append(item.to_ndarray().reshape(-1))
    result = np.concatenate(blocks)
    return result[: LIMIT * audio.RATE], len(result) <= LIMIT * audio.RATE


def clock(value):
    total = 0.0
    for component in value.split(":"):
        total = 60 * total + float(component)
    return total


def captions(path):
    words = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig")):
        rows = block.strip().splitlines()
        for i, line in enumerate(rows):
            if " --> " in line:
                a, _, b, *_ = line.split()
                if (clock(a) + clock(b)) / 2 <= LIMIT:
                    words.extend(re.sub("<[^>]*>", "", s) for s in rows[i + 1 :])
                break
    return " ".join(words)


def records(folder):
    import pyarrow.parquet as pq

    for prefix in ("tedlium-long-form", "rev16"):
        for path in sorted(folder.glob(prefix + "*.parquet")):
            for batch in pq.ParquetFile(path).iter_batches(batch_size=1):
                row = batch.to_pylist()[0]
                x, full = excerpt(io.BytesIO(row["audio"]["bytes"]))
                if len(x) < 180 * audio.RATE:
                    continue
                if prefix == "rev16":
                    ident = "podcast-" + str(row["file_number"])
                    show = hashlib.sha256(row["show_title"].encode()).hexdigest()[:10]
                    yield ident, "podcast", "show-" + show, x, row["transcription"], full
                else:
                    ident = "ted-" + hashlib.sha256(row["speaker_id"].encode()).hexdigest()[:10]
                    yield ident, "talk", ident, x, row["text"], full
    for group, offset in [("cal", 1), ("mit", 2), ("ocw", 1)]:
        for j in range(offset, offset + 4):
            source = group + str(j)
            x, _ = excerpt(str(folder / (source + ".mp4")))
            yield source, "course", "course-" + group, x, captions(folder / (source + ".vtt")), True
    for code in ("4329526", "4351517", "4372696", "4420696"):
        x, _ = excerpt(str(folder / (code + ".wav")))
        with (folder / (code + ".nlp")).open(encoding="utf-8-sig") as f:
            text = " ".join(
                r["token"]
                for r in csv.DictReader(f, delimiter="|")
                if r.get("ts") and 0 <= float(r["ts"]) < LIMIT
            )
        yield "call-" + code, "call", "call-" + code, x, text, True


def prepare(root):
    folder = root / "prepared"
    folder.mkdir(exist_ok=True, parents=True)
    index = []
    for i, (uid, kind, cluster, x, ref, bounded) in enumerate(records(root / "downloads")):
        if not ref.strip() or len(x) < 180 * audio.RATE:
            raise ValueError(uid)
        snr = 10 if i % 5 == 4 else None
        if snr is not None:
            x = noisy(x, snr, uid)
        with wave.open(str(folder / (uid + ".wav")), "wb") as f:
            f.setparams((1, 2, audio.RATE, 0, "NONE", ""))
            f.writeframes(x.astype("<i2", copy=False).tobytes())
        engine.save(folder / (uid + ".json"), {"text": ref, "bounded": bounded})
        index.append(
            {
                "id": uid,
                "category": kind,
                "cluster": cluster,
                "snr": snr,
                "seconds": len(x) / audio.RATE,
                "bounded": bounded,
                "audio_sha256": hashlib.sha256(x.tobytes()).hexdigest(),
            }
        )
        engine.save(root / "progress.json", index)
        print(i + 1, kind, round(len(x) / audio.RATE, 1), flush=True)
    if len(index) != 50 or len({r["id"] for r in index}) != 50:
        raise ValueError("Expected 50 unique sources")
    engine.save(root / "panel.json", index)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--offline", action="store_true")
    a = p.parse_args()
    fetch(a.root / "downloads", a.offline)
    prepare(a.root)
