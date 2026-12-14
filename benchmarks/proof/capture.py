"""Resumable paired ASR capture, deliberately without access to reference strings."""

from __future__ import annotations

import argparse
import hashlib
import time
from pathlib import Path

from syllabraid import Settings, audio, engine


def capture(root: Path, shard: int = 0, workers: int = 1):
    if not 0 <= shard < workers:
        raise ValueError("Invalid shard")
    panel = engine.read(root / "panel.json")
    out = root / "decodes"
    out.mkdir(exist_ok=True)
    for i, clip in enumerate(panel[shard::workers]):
        name = clip["id"]
        raw = audio.pcm(root / "prepared" / (name + ".wav"))
        if hashlib.sha256(raw).hexdigest() != clip["audio_sha256"]:
            raise ValueError("Different audio")
        for model in ["tiny", "parakeet"]:
            path = out / f"{name}-{model}.json"
            if path.exists():
                if engine.read(path).get("audio_sha256") != clip["audio_sha256"]:
                    raise ValueError("Stale cache")
                continue
            s = Settings(
                mode="fast", model=model, language="en", device="cpu", precision="int8", threads=1
            )
            cache = out / f"{name}-{model}-{clip['audio_sha256'][:10]}"
            start = time.perf_counter()
            cpu = time.process_time()
            doc = engine.process(raw, s, cache)
            engine.save(
                path,
                {
                    "audio_sha256": clip["audio_sha256"],
                    "words": doc["words"],
                    "segments": doc["segments"],
                    "duration": doc["duration"],
                    "cpu": time.process_time() - cpu,
                    "elapsed": time.perf_counter() - start,
                },
            )
            print(shard, i, model, "complete", flush=True)
        del raw


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--workers", type=int, default=1)
    a = p.parse_args()
    capture(a.root, a.shard, a.workers)
