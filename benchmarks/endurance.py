"""Synthetic sparse hour to exercise real job storage and interruption, not to estimate lecture WER."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import wave
from pathlib import Path
from unittest.mock import patch

from syllabraid import Settings, audio, jobs
from syllabraid.config import home

from .run import Memory


def run():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        sample = root / "sample.wav"
        audio.convert(Path(__file__).parents[1] / "syllabraid/web/sample.flac", sample)
        snippet = audio.pcm(sample).tobytes()
        source = root / "hour.wav"
        with wave.open(str(source), "wb") as recording:
            recording.setparams((1, 2, audio.RATE, 0, "NONE", ""))
            silence = b"\0" * (2 * audio.RATE * 300 - len(snippet))
            for _ in range(12):
                recording.writeframesraw(snippet)
                recording.writeframesraw(silence)
        options = Settings(mode="adaptive", effort=0, threads=1)
        meter = Memory()
        threading.Thread(target=meter.sample, daemon=True).start()
        start = time.perf_counter()
        clock = time.process_time()
        try:
            with patch.object(jobs, "home", return_value=root / "library"):
                with source.open("rb") as f:
                    uid = jobs.create("hour.wav", f, options)
                path = jobs.path(uid)
                assert not path.is_relative_to(home() / "jobs")

                def interrupt(state):
                    if state["stage"].startswith("First pass 4 "):
                        (path / "cancel").touch()

                try:
                    jobs.run(uid, interrupt)
                    raise RuntimeError("Expected a cancellation")
                except jobs.Cancelled:
                    pass
                cache = path / "cache"
                before = {p: p.stat().st_mtime_ns for p in cache.glob("decode-*.json")}
                assert len(before) == 3 and jobs.all_jobs()[0]["status"] == "cancelled"
                jobs.resume(uid)
                doc = jobs.run(uid)
                assert all(p.stat().st_mtime_ns == stamp for p, stamp in before.items())
                assert doc["duration"] == 3600 and jobs.all_jobs()[0]["status"] == "done"
                assert all(w["end"] <= n["start"] for w, n in zip(doc["words"], doc["words"][1:]))
                sections = {int(w["start"] // 300) for w in doc["words"]}
                span = len(snippet) / (2 * audio.RATE)
                return {
                    "duration": doc["duration"],
                    "speech_copies": 12,
                    "snippet_duration": span,
                    "blocks_with_words": len(sections),
                    "windows": len(doc["audit"]),
                    "words": len(doc["words"]),
                    "checkpoint_files_reused": len(before),
                    "word_midpoints_in_inserted_silence": sum(
                        ((w["start"] + w["end"]) / 2) % 300 > span for w in doc["words"]
                    ),
                    "elapsed": time.perf_counter() - start,
                    "cpu": time.process_time() - clock,
                    "peak": meter.rss,
                    "pcm_bytes": os.path.getsize(path / "audio.wav"),
                }
        finally:
            meter.stop.set()


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
