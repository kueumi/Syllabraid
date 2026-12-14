"""Build twice from HEAD into independent trees and compare. Never uploads anything."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

EPOCH = 1767225600


def canonical(path):
    # setuptools does not stabilize gzip dates and tar owner metadata across builds.
    output = io.BytesIO()
    with (
        tarfile.open(path) as original,
        gzip.GzipFile(fileobj=output, mode="wb", mtime=EPOCH) as stream,
        tarfile.open(mode="w", fileobj=stream) as packed,
    ):
        for info in sorted(original.getmembers(), key=lambda t: t.name):
            if not (info.isfile() or info.isdir()):
                raise ValueError("Unexpected archive member")
            item = info.replace(
                uid=0, gid=0, uname="", gname="", mtime=EPOCH, mode=0o755 if info.isdir() else 0o644
            )
            item.pax_headers = {}
            packed.addfile(item, original.extractfile(info) if info.isfile() else None)
    path.write_bytes(output.getvalue())


def verify(result, version):
    wheels = sorted(result.glob("*.whl"))
    if len(wheels) != 2 or len(list(result.glob("*.tar.gz"))) != 2:
        raise ValueError("Expected exactly two source and wheel pairs")
    seen = set()
    for wheel in wheels:
        with ZipFile(wheel) as z:
            names = set(z.namelist())
            meta = BytesParser().parsebytes(
                z.read(next(k for k in names if k.endswith(".dist-info/METADATA")))
            )
            if meta["Version"] != version or names.intersection(seen) or z.testzip():
                raise ValueError("Version, file ownership or integrity mismatch")
            seen.update(names)
            requirements = meta.get_all("Requires-Dist", [])
            if meta["Name"] == "syllabraid-proof":
                if (
                    requirements
                    or "syllabraid_proof/profile.json" not in names
                    or not any(n.endswith("/NOTICE") for n in names)
                ):
                    raise ValueError("Standalone must be self-contained")
            elif (
                meta["Name"] != "syllabraid"
                or f"syllabraid-proof=={version}" not in requirements
                or not {
                    "syllabraid/web/proof.flac",
                    "syllabraid/web/index.html",
                    "syllabraid/models.json",
                }
                <= names
            ):
                raise ValueError("Incomplete app distribution")
            if not any(n.endswith("/LICENSE") for n in names):
                raise ValueError("Missing license")


def build(tree, result, offline):
    tree.mkdir()
    snapshot = subprocess.check_output(["git", "archive", "--format=tar", "HEAD"])
    with tarfile.open(fileobj=io.BytesIO(snapshot)) as archive:
        archive.extractall(tree, filter="data")
    version = tomllib.loads((tree / "pyproject.toml").read_text(encoding="utf8"))["project"]["version"]
    env = dict(os.environ, SOURCE_DATE_EPOCH=str(EPOCH), PYTHONHASHSEED="0", UV_LINK_MODE="copy")
    for pkg in ["syllabraid_proof", "."]:
        subprocess.run(
            [
                "uv",
                "build",
                "--quiet",
                "--python",
                "3.12",
                "--no-sources",
                "--out-dir",
                str(result),
                *(["--offline"] if offline else []),
                pkg,
            ],
            cwd=tree,
            env=env,
            check=True,
        )
    for sdist in result.glob("*.tar.gz"):
        canonical(sdist)
    verify(result, version)
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(result.glob("*.whl")) + sorted(result.glob("*.tar.gz"))
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path, help="New folder, e.g. dist/rc1")
    p.add_argument("--offline", action="store_true")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        one = build(root / "source-1", root / "out-1", args.offline)
        two = build(root / "source-2", root / "out-2", args.offline)
        if one != two:
            raise SystemExit(f"Different artifacts\n{one}\n{two}")
        args.destination.mkdir(parents=True, exist_ok=False)
        for name, value in one.items():
            shutil.copyfile(root / "out-1" / name, args.destination / name)
            print(f"{value}  {name}")


if __name__ == "__main__":
    main()
