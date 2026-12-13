"""Score the captioned interval only. No source text or audio belongs in release records."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from syllabraid import audio, engine
from syllabraid.config import Settings

from .metrics import errors, normalize
from .run import Memory


def reference(path: Path) -> tuple[str, float, float]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    spans = [line for line in lines if " --> " in line]

    def seconds(s):
        h, m, t = s.split(":")
        return float(h) * 3600 + float(m) * 60 + float(t)

    text = " ".join(line for line in lines if " --> " not in line and line.strip() != "WEBVTT")
    return re.sub("<[^>]*>", "", text), seconds(spans[0].split()[0]), seconds(spans[-1].split()[2])


def trial(root: Path, work: Path):
    import threading

    work.mkdir(exist_ok=True, parents=True)
    mem = Memory()
    threading.Thread(target=mem.sample, daemon=True).start()
    start = time.perf_counter()
    cpu = time.process_time()
    ref, a, b = reference(root / "mit.vtt")
    wav = work / "lecture.wav"
    if not wav.exists():
        audio.convert(root / "mit.mp4", wav)
    raw = audio.pcm(wav)[round(a * audio.RATE) : round(b * audio.RATE)]
    terms = Path("examples/linear-algebra.txt").read_text().splitlines()
    s = Settings(mode="adaptive", threads=1, review_seconds=120, glossary=terms)

    def update(f, m):
        print(f"{f:.2f} {m}", file=sys.stderr, flush=True)

    doc = engine.process(raw, s, work / "cache", update)
    out = " ".join(seg["text"] for seg in doc["segments"])
    elapsed = time.perf_counter() - start
    cpu = time.process_time() - cpu
    mem.stop.set()
    engine.save(work / "private.json", doc)
    tally = {}
    for term in terms:
        name = normalize(term.split("|")[0])

        def count(text, name=name):
            return len(re.findall(r"(?<!\w)" + re.escape(name) + r"(?!\w)", normalize(text)))

        tally[name] = [count(ref), count(out)]
    return {
        **errors(ref, out),
        "seconds": doc["duration"],
        "windows": len(doc["audit"]),
        "elapsed": elapsed,
        "cpu": cpu,
        "peak": mem.rss,
        "allocation": doc["allocation"],
        "terms": tally,
        "listening_seconds": sum(e["seconds"] for e in doc["review"]),
        "review_cues": len(doc["review"]),
        "cues": len(doc["segments"]),
        "parakeet": sum(a["routing"]["final"] == "parakeet" for a in doc["audit"]),
    }


if __name__ == "__main__":
    print(json.dumps(trial(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
