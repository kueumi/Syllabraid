"""Deterministic LibriSpeech manifests. Run once per split."""

import argparse
import hashlib
import json
from pathlib import Path


def manifest(root: Path, split: str, per: int):
    for speaker in sorted((root / split).iterdir()):
        if not speaker.is_dir():
            continue
        refs = {}
        for f in speaker.rglob("*.trans.txt"):
            for line in f.read_text().splitlines():
                uid, text = line.split(" ", 1)
                refs[uid] = text
        ranked = sorted(refs, key=lambda uid: hashlib.sha256(uid.encode()).digest())
        for uid in ranked[:per]:
            yield {
                "id": uid,
                "audio": str((speaker / uid.split("-")[1] / f"{uid}.flac").resolve()),
                "text": refs[uid],
                "speaker": speaker.name,
                "language": "en",
                "split": split,
            }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("split", choices=["dev-clean", "test-clean", "dev-other", "test-other"])
    p.add_argument("--per", type=int, default=2)
    a = p.parse_args()
    for row in manifest(a.root, a.split, a.per):
        print(json.dumps(row))
