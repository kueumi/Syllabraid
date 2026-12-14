"""Development-only long-file regression. Reuse the original adaptive ASR evidence."""

import json
import sys
import tempfile
import time
import wave
from pathlib import Path

from syllabraid import audio, engine
from syllabraid.config import Hypothesis, Word
from syllabraid_proof import analyze, plan

from ..learn import labels
from ..lecture import reference


def run(source: Path, folder: Path):
    ref, a, b = reference(source / "mit.vtt")
    data = engine.read(folder / "private.json")
    raw = audio.pcm(folder / "lecture.wav")[round(a * audio.RATE) : round(b * audio.RATE)]
    truth = labels(
        ref,
        Hypothesis(
            "adaptive", [Word(w["text"], w["start"], w["end"], w["confidence"]) for w in data["words"]]
        ),
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "trim.wav"
        with wave.open(str(path), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", ""))
            f.writeframes(raw.tobytes())
        start = time.process_time()
        doc = analyze(data, language="en", audio=path)
        elapsed = time.process_time() - start
    results = {
        "duration": doc["duration"],
        "words": len(truth),
        "emitted_errors": sum(truth),
        "features_cpu": elapsed,
    }
    for method in ["greedy", "exact"]:
        start = time.process_time()
        q = plan(doc, 120, method=method)
        cpu = time.process_time() - start
        selected = {doc["words"][i]["source_index"] for r in q["queue"] for i in r["indices"]}
        results[method] = {
            "playback": q["listening_seconds"],
            "reviewed_words": len(selected),
            "reviewed_errors": sum(truth[i] for i in selected),
            "clips": len(q["queue"]),
            "cpu": cpu,
        }
    return results


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
