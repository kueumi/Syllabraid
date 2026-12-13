"""Replay alternative selectors on the *same* window-level evidence. No timing claims."""

import json
import sys
import tempfile
from pathlib import Path

import pyarrow.parquet as pq

from syllabraid import audio, engine
from syllabraid.config import Hypothesis, Settings, Word
from syllabraid.consensus import finish, reconcile, retry

from .metrics import errors, timing


def trial(raw, ref, aligned):
    with tempfile.TemporaryDirectory() as d:
        s = Settings(
            model="base.en", second="parakeet", language="en", mode="offline", threads=1, device="cpu"
        )
        doc = engine.process(raw, s, Path(d))
    tracks = {"whisper": [], "parakeet": [], "accurate": [], "pair": doc["words"]}
    extra = 0
    for item in doc["audit"]:
        a, b = [Hypothesis(h["source"], [Word(**w) for w in h["words"]]) for h in item["candidates"]]
        check = retry(a, s.threshold)
        extra += check
        for name, words in [
            ("whisper", a.words),
            ("parakeet", b.words),
            ("accurate", reconcile([a, b])[0] if check else a.words),
        ]:
            for w in finish(words, 0, len(raw) / 16000):
                tracks[name].append(
                    {**w, "start": w["start"] + item["offset"], "end": w["end"] + item["offset"]}
                )
    record = {"id": ref["id"], "windows": len(doc["audit"]), "extra": extra}
    for name, words in tracks.items():
        text = " ".join(seg["text"] for seg in engine.cues(words, False))
        record[name] = {**timing(aligned, words), **errors(ref["text"], text)}
    return record


def run(manifest, path):
    data = pq.read_table(path, columns=["id", "words"]).to_pylist()
    times = {
        r["id"]: [{"text": w["word"], "start": w["start"], "end": w["end"]} for w in r["words"]]
        for r in data
    }
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "input.wav"
        for line in manifest.read_text().splitlines():
            ref = json.loads(line)
            audio.convert(Path(ref["audio"]), wav)
            print(json.dumps(trial(audio.pcm(wav), ref, times.get(ref["id"], []))), flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2])
