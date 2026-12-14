"""Prepare local pilot stimuli and score a single anonymized saved transcript offline."""

from __future__ import annotations

import argparse
import json
import tempfile
import wave
from pathlib import Path

from syllabraid import Settings, audio, engine

from ..metrics import errors


def prepare(lib: Path, run: Path, dest: Path):
    exclude = {json.loads(row)["id"] for row in (run / "panel.jsonl").read_text().splitlines()}
    dest.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for label, speaker, chapter in [("A", "1462", "170138"), ("B", "1988", "147956")]:
            folder = lib / "dev-clean" / speaker / chapter
            rows = next(folder.glob("*.trans.txt")).read_text().splitlines()
            sentences = []
            ids = []
            wav = dest / f"{label}.wav"
            with wave.open(str(wav), "wb") as f:
                f.setparams((1, 2, 16000, 0, "NONE", ""))
                for row in rows:
                    uid, sentence = row.split(" ", 1)
                    if uid in exclude:
                        continue
                    ids.append(uid)
                    sentences.append(sentence)
                    p = base / "clip.wav"
                    audio.convert(folder / (uid + ".flac"), p)
                    f.writeframesraw(audio.pcm(p).tobytes())
                    f.writeframesraw(bytes(8000))
                    if f.tell() >= 100 * 16000:
                        break
            cfg = Settings(
                mode="fast", model="tiny", language="en", precision="int8", device="cpu", threads=1
            )
            doc = engine.process(audio.pcm(wav), cfg, base / label)
            words = [{k: w[k] for k in ["text", "start", "end", "confidence"]} for w in doc["words"]]
            plain = [{k: v for k, v in w.items() if k != "confidence"} for w in words]
            for variant, items in [("assisted", words), ("ordinary", plain)]:
                engine.save(dest / f"{label}-{variant}.json", items)
            (dest / f"{label}-reference.txt").write_text("\n".join(sentences) + "\n", encoding="utf8")
            engine.save(
                dest / f"{label}-provenance.json",
                {"ids": ids, "duration": doc["duration"], "model": "tiny"},
            )
            print(label, doc["duration"], len(words), flush=True)


def score(folder: Path, label: str, saved: Path) -> dict:
    ref = (folder / f"{label}-reference.txt").read_text(encoding="utf8")
    words = engine.read(folder / f"{label}-ordinary.json")
    before = errors(ref, " ".join(w["text"] for w in words))
    after = errors(ref, saved.read_text(encoding="utf-8-sig"))
    return {
        "reference_words": before["nw"],
        "initial_edits": before["we"],
        "final_edits": after["we"],
        "initial_wer": before["we"] / before["nw"],
        "final_wer": after["we"] / before["nw"],
        "net_edits_removed": before["we"] - after["we"],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    cmd = p.add_subparsers(dest="command", required=True)
    build = cmd.add_parser("prepare")
    build.add_argument("lib", type=Path)
    build.add_argument("run", type=Path)
    build.add_argument("dest", type=Path)
    check = cmd.add_parser("score")
    check.add_argument("folder", type=Path)
    check.add_argument("label", choices=["A", "B"])
    check.add_argument("saved", type=Path)
    args = p.parse_args()
    if args.command == "prepare":
        prepare(args.lib, args.run, args.dest)
    else:
        print(json.dumps(score(args.folder, args.label, args.saved), indent=2))
