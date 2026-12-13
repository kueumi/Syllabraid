"""Extract a small, deterministic panel from FLEURS test archives, without extracting arbitrary paths."""

import json
import sys
import tarfile
from pathlib import Path

REVISION = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"


def build(root: Path, locale: str, n: int):
    rows = {}
    for row in (root / f"{locale}.tsv").read_text(encoding="utf8").splitlines():
        uid, file, text, *_ = row.split("\t")
        if uid not in rows:
            rows[uid] = (file, text)
        if len(rows) >= n:
            break
    wanted = {"test/" + file for file, _ in rows.values()}
    with tarfile.open(root / f"{locale}.tar.gz", mode="r|gz") as archive:
        for member in archive:
            if member.name not in wanted:
                continue
            if not member.isfile() or member.size > 16 * 1024 * 1024:
                raise ValueError("Expected a short WAV file")
            (root / Path(member.name).name).write_bytes(archive.extractfile(member).read())
            wanted.remove(member.name)
            if not wanted:
                break
    if wanted:
        raise ValueError("Missing test recordings")
    for uid, (file, text) in rows.items():
        yield {
            "id": locale + "-" + uid,
            "language": locale[:2],
            "split": "fleurs-test-" + locale,
            "audio": str((root / Path(file).name).resolve()),
            "text": text,
        }


if __name__ == "__main__":
    for locale in ("fr_fr", "es_419"):
        for row in build(Path(sys.argv[1]), locale, int(sys.argv[2])):
            print(json.dumps(row))
