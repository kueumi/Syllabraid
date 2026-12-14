"""Verify the bundled demonstrations and optional pilot against local OpenSLR 12 dev-clean."""

import argparse
import tempfile
from pathlib import Path

from syllabraid import audio, engine


def check(root, media, ref, ids):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "converted.wav"
        audio.convert(media, work)
        supplied = audio.pcm(work).tobytes()
        expected = bytearray()
        transcript = []
        for uid in ids:
            speaker, book, _ = uid.split("-")
            source = root / "dev-clean" / speaker / book
            rows = (source / f"{speaker}-{book}.trans.txt").read_text(encoding="utf8").splitlines()
            transcript.append(dict(line.split(" ", 1) for line in rows)[uid])
            audio.convert(source / f"{uid}.flac", work)
            expected.extend(audio.pcm(work).tobytes())
            expected.extend(bytes(8000))
        if supplied != expected or transcript != ref.read_text(encoding="utf8").splitlines():
            raise ValueError(f"PCM or reference differs for {media.name}")
        print(
            media.name,
            len(ids),
            "utterances,",
            len(supplied) / 32000,
            "seconds, matched PCM and source reference",
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lib", type=Path)
    p.add_argument("--pilot", type=Path)
    args = p.parse_args()
    web = Path("syllabraid/web")
    if (web / "sample.flac").read_bytes() != (
        args.lib / "dev-clean/1272/128104/1272-128104-0000.flac"
    ).read_bytes():
        raise ValueError("Source differs for sample.flac")
    check(
        args.lib,
        web / "proof.flac",
        Path("examples/proof-reference.txt"),
        [f"1272-128104-{i:04d}" for i in range(8)],
    )
    if folder := args.pilot:
        for letter in "AB":
            check(
                args.lib,
                folder / f"{letter}.wav",
                folder / f"{letter}-reference.txt",
                engine.read(folder / f"{letter}-provenance.json")["ids"],
            )
            ordinary = engine.read(folder / f"{letter}-ordinary.json")
            assisted = engine.read(folder / f"{letter}-assisted.json")
            if ordinary != [{k: v for k, v in w.items() if k != "confidence"} for w in assisted]:
                raise ValueError("Pilot drafts differ")


if __name__ == "__main__":
    main()
