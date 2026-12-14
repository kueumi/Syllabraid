"""Rebuild the offline tutorial with FFmpeg, a local Tiny model and LibriSpeech dev-clean."""

from __future__ import annotations

import argparse
import subprocess
import tempfile
import wave
from pathlib import Path

from syllabraid import Settings, audio, engine

WEB = Path("syllabraid/web")


def build(source: Path):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        wav = base / "demo.wav"
        with wave.open(str(wav), "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", ""))
            for i in range(8):
                p = base / f"{i}.wav"
                audio.convert(source / "dev-clean" / "1272" / "128104" / f"1272-128104-{i:04}.flac", p)
                out.writeframesraw(audio.pcm(p).tobytes())
                out.writeframesraw(bytes(8000))
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(wav),
                "-map_metadata",
                "-1",
                str(WEB / "proof.flac"),
            ],
            check=True,
        )
        cfg = Settings(
            mode="fast",
            model="tiny",
            language="en",
            device="cpu",
            precision="int8",
            threads=1,
            review_seconds=10,
        )
        doc = engine.process(audio.pcm(wav), cfg, base / "cache")
        doc["demo"] = True
        engine.save(WEB / "proof.json", doc)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    build(p.parse_args().source)
