"""Synthetic turn boundaries from alternating held-out LibriSpeech recordings."""

import json
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from syllabraid import audio

from .libri import manifest


def build(root: Path, folder: Path):
    clips = list(manifest(root, "test-clean", 2))
    for i in range(0, 16, 4):
        uid = f"duet-{i // 4}"
        path = folder / (uid + ".wav")
        doc = {
            "id": uid,
            "language": "en",
            "audio": str(path.resolve()),
            "split": "assembled",
            "turns": [],
            "text": "",
            "silences": [],
        }
        with tempfile.TemporaryDirectory() as d, wave.open(str(path), "wb") as out:
            tmp = Path(d) / "part.wav"
            out.setparams((1, 2, 16000, 0, "NONE", ""))
            for idx in [0, 2, 1, 3]:
                clip = clips[i + idx]
                audio.convert(Path(clip["audio"]), tmp)
                start = out.tell() / 16000
                out.writeframes(audio.pcm(tmp).tobytes())
                stop = out.tell() / 16000
                doc["text"] += " " + clip["text"]
                doc["turns"].append({"start": start, "end": stop, "speaker": clip["speaker"]})
                out.writeframes(np.zeros(32000, dtype="<i2").tobytes())
                doc["silences"].append([stop, stop + 2])
        yield doc


if __name__ == "__main__":
    for row in build(Path(sys.argv[1]), Path(sys.argv[2])):
        print(json.dumps(row))
