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
    with tarfile.open(root / f"{locale}.tar.gz") as archive:
        for uid, (file, text) in rows.items():
            member = archive.getmember("test/" + file)
            if not member.isfile():
                raise ValueError("Expected a WAV file")
            target = root / Path(file).name
            target.write_bytes(archive.extractfile(member).read())
            yield {
                "id": locale + "-" + uid,
                "language": locale[:2],
                "split": "fleurs-test-" + locale,
                "audio": str(target.resolve()),
                "text": text,
            }


if __name__ == "__main__":
    for locale in ("fr_fr", "es_419"):
        for row in build(Path(sys.argv[1]), locale, int(sys.argv[2])):
            print(json.dumps(row))
