"""Development-only selective recheck using the licensed demo. Never rewrite user words."""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

from syllabraid import audio, engine, models
from syllabraid_proof import analyze, plan

from ..metrics import errors


def run():
    web = Path("syllabraid/web")
    demo = engine.read(web / "proof.json")
    ref = Path("examples/proof-reference.txt").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "audio.wav"
        audio.convert(web / "proof.flac", p)
        x = audio.samples(audio.pcm(p))
        doc = analyze(demo, language="en", audio=p)
    queue = plan(doc, 10)["queue"]
    start = time.process_time()
    decoder = models.load("parakeet", "cpu", "int8", 1)
    decoder.decode(x[:16000], "en", 1, "")
    warmup = time.process_time() - start

    def decode(regions):
        output = []
        start = time.process_time()
        for left, right in regions:
            hyp = decoder.decode(x[round(left * 16000) : round(right * 16000)], "en", 1, "")
            output.append([(left + w.mid, w.text.strip()) for w in hyp.words])
        return output, {
            "cpu": time.process_time() - start,
            "seconds": sum(b - a for a, b in regions),
            "calls": len(regions),
        }

    # Fixed rules: give one extra second either side to ASR. In the *simulation* alone
    # splice by midpoint within the unexpanded playback clip, keeping all other words.
    ordered = sorted(queue, key=lambda q: q["start"])
    checks, partial = decode(
        [(max(0, q["start"] - 1), min(demo["duration"], q["end"] + 1)) for q in ordered]
    )
    complete, full = decode([(0, demo["duration"])])
    draft = [((w["start"] + w["end"]) / 2, w["text"]) for w in doc["words"]]
    patched = draft.copy()
    for q, pred in zip(ordered, checks, strict=True):
        a, b = q["start"], q["end"]
        patched = [t for t in patched if not a <= t[0] < b] + [t for t in pred if a <= t[0] < b]

    def measure(words):
        return errors(ref, " ".join(w for _, w in sorted(words, key=lambda pair: pair[0])))

    return {
        "warmup_cpu": warmup,
        "tiny": measure(draft),
        "selective": {**partial, **measure(patched)},
        "full": {**full, **measure(complete[0])},
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
