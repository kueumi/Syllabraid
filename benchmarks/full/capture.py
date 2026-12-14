"""Capture complete recordings without reading any reference content into inference."""

from __future__ import annotations

import argparse
import hashlib
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import psutil

from syllabraid import Settings, adaptive, audio, engine
from syllabraid.consensus import finish

MANIFEST = Path(__file__).with_name("sources.json")
MODELS = ("tiny", "parakeet")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inputs(root: Path, offline: bool):
    import httpx

    down = root / "downloads"
    down.mkdir(exist_ok=True, parents=True)
    for uid, spec in engine.read(MANIFEST).items():
        for entry in spec.values():
            p = down / entry["file"]
            if not p.exists() and not offline:
                temp = p.with_suffix(p.suffix + ".part")
                with (
                    httpx.stream("GET", entry["url"], follow_redirects=True, timeout=180) as r,
                    temp.open("wb") as f,
                ):
                    r.raise_for_status()
                    for data in r.iter_bytes(2**20):
                        f.write(data)
                if digest(temp) != entry["sha256"]:
                    raise ValueError("Unexpected download")
                temp.replace(p)
            if digest(p) != entry["sha256"]:
                raise ValueError("Incorrect input hash")
        path = root / (uid + ".wav")
        audio.convert(down / spec["audio"]["file"], path)
        raw = audio.pcm(path)
        windows = audio.windows(raw, lambda: None)
        engine.save(
            root / (uid + ".json"),
            {"windows": windows, "duration": len(raw) / audio.RATE, "sha": digest(path)},
        )
        print(uid, "prepared", len(windows), "windows", flush=True)


def peak():
    proc = psutil.Process()
    if os.name == "nt":
        return proc.memory_info().peak_wset
    import resource
    import sys

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def infer(work):
    root, uid, model, ix, identity = work
    p = root / "cache" / f"{uid}-{model}-{ix}.json"
    if p.exists():
        if engine.read(p)["sha"] != identity:
            raise ValueError("Stale capture")
        return
    s = Settings(mode="fast", model=model, language="en", device="cpu", precision="int8", threads=1)
    raw = audio.pcm(root / (uid + ".wav"))
    spans = engine.read(root / (uid + ".json"))["windows"]
    a, b, lo, hi = adaptive.clip_bounds(spans, ix, len(raw))
    t, cpu = time.perf_counter(), time.process_time()
    hyp = engine.infer(audio.samples(raw[a:b]), s, lambda: None)[0]
    chosen = [
        replace(w, start=w.start + a / audio.RATE, end=w.end + a / audio.RATE)
        for w in hyp.words
        if lo <= w.mid * audio.RATE + a < hi
    ]
    words = finish(chosen, max(lo, a) / audio.RATE, min(hi, b) / audio.RATE)
    engine.save(
        p,
        {
            "sha": identity,
            "words": words,
            "cpu": time.process_time() - cpu,
            "wall": time.perf_counter() - t,
            "peak": peak(),
        },
    )


def capture(root, workers):
    (root / "cache").mkdir(exist_ok=True)
    for model in MODELS:
        work = []
        for uid in engine.read(MANIFEST):
            row = engine.read(root / (uid + ".json"))
            if row["sha"] != digest(root / (uid + ".wav")):
                raise ValueError("Different PCM")
            for i in range(len(row["windows"])):
                work.append((root, uid, model, i, row["sha"]))
        t = time.perf_counter()
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for n, _ in enumerate(pool.map(infer, work), 1):
                if n % 50 == 0 or n == len(work):
                    print(model, n, len(work), round(time.perf_counter() - t, 1), flush=True)
        for uid in engine.read(MANIFEST):
            meta = engine.read(root / (uid + ".json"))
            rows = [
                engine.read(root / "cache" / f"{uid}-{model}-{i}.json")
                for i in range(len(meta["windows"]))
            ]
            engine.save(
                root / f"{uid}-{model}.json",
                {
                    "sha": meta["sha"],
                    "duration": meta["duration"],
                    "words": [w for row in rows for w in row["words"]],
                    "cpu": sum(r["cpu"] for r in rows),
                    "wall_sum": sum(r["wall"] for r in rows),
                    "peak": max(r["peak"] for r in rows),
                },
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--offline", action="store_true")
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    if not args.resume:
        inputs(args.root, args.offline)
    capture(args.root, args.workers)
