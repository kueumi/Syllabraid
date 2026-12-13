"""One decoder configuration per fresh process. Print machine-readable paired records."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import psutil

from syllabraid import audio, engine, models
from syllabraid.config import Settings, render

from .metrics import diarization, errors, timing


def noisy(x: np.ndarray, snr: float, uid: str) -> np.ndarray:
    rng = np.random.default_rng(int(hashlib.sha256(uid.encode()).hexdigest()[:8], 16))
    rms = np.sqrt(np.mean(x.astype(float) ** 2))
    return np.rint(
        np.clip(x + rng.normal(size=len(x)) * rms * 10 ** (-snr / 20), -32768, 32767)
    ).astype("<i2")


class Memory:
    def __init__(self):
        self.rss = 0
        self.gpu = None
        self.stop = threading.Event()

    def sample(self):
        proc = psutil.Process()
        smi = shutil.which("nvidia-smi")
        while not self.stop.is_set():
            self.rss = max(self.rss, proc.memory_info().rss)
            if smi:
                try:
                    lines = subprocess.check_output(
                        [
                            smi,
                            "--query-compute-apps=pid,used_gpu_memory",
                            "--format=csv,noheader,nounits",
                        ],
                        timeout=3,
                        text=True,
                    )
                    mib = sum(
                        int(line.split(",")[1])
                        for line in lines.splitlines()
                        if int(line.split(",")[0]) == os.getpid()
                    )
                    if mib:
                        self.gpu = max(self.gpu or 0, mib)
                except (ValueError, subprocess.SubprocessError, OSError):
                    smi = None
            self.stop.wait(0.25 if smi else 0.05)


def run(row: dict, s: Settings, standalone: bool, noise: float | None, work: Path) -> dict:
    fn = work / "input.wav"
    audio.convert(Path(row["audio"]), fn)
    raw = audio.pcm(fn)
    if noise is not None:
        raw = noisy(raw, noise, row["id"])
    start = time.perf_counter()
    if standalone:
        h = models.decode(s.model, s, audio.samples(raw), 5)
        text = render(h.words)
        words = [vars(w) for w in h.words]
        turns = []
        passes = 1
    else:
        result = engine.process(raw, s, work / "cache")
        text = " ".join(seg["text"] for seg in result["segments"])
        words, turns = result["words"], result["turns"]
        passes = sum(len(a["candidates"]) for a in result["audit"])
    elapsed = time.perf_counter() - start
    stats = errors(row["text"], text)
    if "words" in row:
        stats.update(timing(row["words"], words))
    if "turns" in row:
        stats.update(diarization(row["turns"], turns))
    if "silences" in row:
        stats["silent_windows"] = len(row["silences"])
        stats["nonempty_silences"] = sum(
            any(a <= (w["start"] + w["end"]) / 2 < b for w in words) for a, b in row["silences"]
        )
    return {
        **stats,
        "id": row["id"],
        "speaker": row.get("speaker", row["id"]),
        "split": row["split"],
        "snr": noise,
        "duration": len(raw) / audio.RATE,
        "time": elapsed,
        "passes": passes,
        "api_usd": 0.0,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("model")
    p.add_argument(
        "--mode", choices=["standalone", "fast", "accurate", "offline"], default="standalone"
    )
    p.add_argument("--second")
    p.add_argument("--threads", type=int, default=3)
    p.add_argument("--device", default="cpu")
    p.add_argument("--speakers", type=int, default=0)
    p.add_argument("--noise", type=float)
    args = p.parse_args()
    mem = Memory()
    thread = threading.Thread(target=mem.sample, daemon=True)
    thread.start()
    for line in args.manifest.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        s = Settings(
            model=args.model,
            second=args.second,
            device=args.device,
            threads=args.threads,
            language=row.get("language"),
            speakers=args.speakers,
            mode="fast" if args.mode == "standalone" else args.mode,
        )
        with tempfile.TemporaryDirectory() as d:
            r = run(row, s, args.mode == "standalone", args.noise, Path(d))
        print(
            json.dumps(
                dict(
                    r,
                    mode=args.mode,
                    settings=s.model_dump(),
                    rss=mem.rss,
                    gpu_mib=mem.gpu,
                    platform=platform.platform(),
                )
            ),
            flush=True,
        )
    mem.stop.set()
    thread.join()


if __name__ == "__main__":
    main()
