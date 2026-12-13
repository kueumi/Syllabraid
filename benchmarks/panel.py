"""Frozen speaker partitions and globally unique reference sentences."""

import hashlib
import json
import sys
from pathlib import Path

from .libri import manifest
from .metrics import normalize


def rank(s: str) -> str:
    return hashlib.sha256(("syllabraid-02/" + s).encode()).hexdigest()


def build(root: Path):
    used = {"1272-128104-0000"}
    sentences = set()
    for split in ["dev-clean", "test-clean"]:
        for r in manifest(root, split, 2):
            used.add(r["id"])
            sentences.add(normalize(r["text"]))
    parts = {"fit": [], "cal": [], "test": []}
    for source in ("dev-clean", "dev-other", "test-clean", "test-other"):
        rows = list(manifest(root, source, 10000))
        speakers = sorted({r["speaker"] for r in rows}, key=rank)
        if len(speakers) < 25:
            raise ValueError("Missing speakers in " + source)
        boundary = round(0.6 * len(speakers))
        for part, group, n in (
            [("fit", speakers[:boundary], 120), ("cal", speakers[boundary:], 80)]
            if source.startswith("dev")
            else [("test", speakers, 400 if source == "test-clean" else 600)]
        ):
            queues = {
                s: sorted([r for r in rows if r["speaker"] == s], key=lambda r: rank(r["id"]))
                for s in group
            }
            count = 0
            while count < n:
                if not any(queues.values()):
                    raise ValueError("Not enough recordings")
                for s in group:
                    if count == n:
                        break
                    if not queues[s]:
                        continue
                    r = queues[s].pop()
                    text = normalize(r["text"])
                    if r["id"] in used or text in sentences:
                        continue
                    used.add(r["id"])
                    sentences.add(text)
                    parts[part].append(dict(r, part=part, snr=[None, None, None, 15, 5][count % 5]))
                    count += 1
    seen = set()
    for group in parts.values():
        ids = {r["speaker"] for r in group}
        if seen & ids:
            raise ValueError("Speaker leakage")
        seen.update(ids)
        yield from sorted(group, key=lambda r: rank("order" + r["id"]))


if __name__ == "__main__":
    for row in build(Path(sys.argv[1])):
        print(json.dumps(row))
