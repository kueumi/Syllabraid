"""Cache raw evidence privately. Workers are independent and each uses one inference thread."""

import argparse
import json
import tempfile
import threading
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
import psutil

from syllabraid import audio, models
from syllabraid.config import Settings
from syllabraid.engine import save

from .run import Memory, noisy


def main():
    p = argparse.ArgumentParser()
    p.add_argument("panel", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--models", nargs="+", default=["tiny", "parakeet"])
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--part", choices=["fit", "cal", "test"])
    a = p.parse_args()
    if a.workers < 1 or not 0 <= a.shard < a.workers:
        p.error("Use a shard between 0 and workers - 1")
    a.out.mkdir(exist_ok=True, parents=True)
    settings = Settings(model="tiny", mode="fast", language="en", device="cpu", threads=1)
    rows = [json.loads(line) for line in a.panel.read_text().splitlines()]
    rows = [r for r in rows if not a.part or r["part"] == a.part]
    with tempfile.TemporaryDirectory() as d:
        fn = Path(d) / "clip.wav"
        mem = Memory()
        threading.Thread(target=mem.sample, daemon=True).start()
        proc = psutil.Process()
        for name in a.models:
            models.decode(name, settings, audio.samples(np.zeros(16000)), 1 if name == "tiny" else 5)
        for i, row in enumerate(rows[a.shard :: a.workers]):
            if not row["id"] or any(not (c.isalnum() or c in "_-") for c in row["id"]):
                raise ValueError("Invalid recording ID")
            settings.language = row.get("language", "en")
            path = a.out / (row["id"] + ".json")
            if path.exists():
                cached = json.loads(path.read_text())
                if (
                    cached["snr"] != row["snr"]
                    or list(cached["runs"]) != a.models
                    or cached.get("language", "en") != settings.language
                    or row["id"] != cached["id"]
                ):
                    raise ValueError("Stale cache")
                continue
            audio.convert(Path(row["audio"]), fn)
            raw = audio.pcm(fn)
            if row["snr"] is not None:
                raw = noisy(raw, row["snr"], row["id"])
            x = audio.samples(raw)
            del raw
            runs = {}
            for name in a.models:
                start = time.perf_counter()
                cpu = time.process_time()
                h = models.decode(name, settings, x, 1 if name == "tiny" else 5)
                elapsed = time.perf_counter() - start
                cost = time.process_time() - cpu
                runs[name] = {
                    "h": asdict(h),
                    "elapsed": elapsed,
                    "cpu": cost,
                    "rss": proc.memory_info().rss,
                }
            save(
                path,
                {
                    "id": row["id"],
                    "language": settings.language,
                    "snr": row["snr"],
                    "duration": len(x) / audio.RATE,
                    "runs": runs,
                    "peak": mem.rss,
                },
            )
            if i % 25 == 0:
                print(a.shard, i, row["part"], flush=True)
        mem.stop.set()


if __name__ == "__main__":
    main()
