"""Explicit download of licensed research panels. No models or audio are redistributed."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import tarfile
from pathlib import Path

import httpx

from .fleurs import REVISION

SHA = {
    name: digest
    for digest, name in (
        line.split() for line in Path(__file__).with_name("data.sha256").read_text().splitlines()
    )
}
HF = "https://huggingface.co/datasets/"
DATA = {
    "libri": {
        f"{name}.tar.gz": f"https://openslr.elda.org/resources/12/{name}.tar.gz"
        for name in ["dev-clean", "dev-other", "test-clean", "test-other"]
    },
    "ami": {
        "ami.parquet": HF
        + "edinburghcstr/ami/resolve/46f28f2503e2ec48f8867a84eef356c70476beab/sdm/test-00000-of-00004.parquet"
    },
    "transfer": {
        "earn.parquet": HF
        + "distil-whisper/earnings22/resolve/0a034f9ed86d33a3859d9025d3e621cf243773ab/chunked/test-00000-of-00038-6f4f182bdbb6f186.parquet",
        **{
            lang + ext: HF + f"google/fleurs/resolve/{REVISION}/data/{lang}/{source}"
            for lang in ["fr_fr", "es_419"]
            for ext, source in [(".tsv", "test.tsv"), (".tar.gz", "audio/test.tar.gz")]
        },
    },
    "mit-ocw": {
        "mit.mp4": "https://archive.org/download/MIT18.06S05_MP4/01.mp4",
        "mit.vtt": "https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/d292ec07b3ed5124ae1409dc520e61fe_J7DzL2_Na80.vtt",
    },
}


def download(url: str, path: Path, offline: bool) -> None:
    if offline and not path.is_file():
        raise FileNotFoundError(path.name)
    source = path if path.is_file() else path.with_suffix(path.suffix + ".partial")
    if source != path:
        with httpx.stream("GET", url, timeout=180, follow_redirects=True) as response:
            response.raise_for_status()
            with source.open("wb") as out:
                for chunk in response.iter_bytes(2**20):
                    out.write(chunk)
    with source.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA[path.name]:
            raise ValueError(f"Digest mismatch for {path.name}")
    if source != path:
        source.replace(path)


def extract_libri(path: Path):
    # Only copy plain ASR data under the expected split. Ignore links and unrelated files.
    with tarfile.open(path, mode="r|gz") as tf:
        for entry in tf:
            if not entry.isfile() or not entry.name.endswith((".flac", ".trans.txt")):
                continue
            parts = Path(entry.name).parts
            if (
                len(parts) != 5
                or parts[:2] != ("LibriSpeech", path.name.removesuffix(".tar.gz"))
                or not all(p.isdecimal() for p in parts[2:4])
            ):
                raise ValueError("Unexpected corpus member")
            dest = path.parent.joinpath(*parts)
            if not dest.resolve().is_relative_to(path.parent.resolve()):
                raise ValueError("Unexpected extraction target")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("wb") as out:
                shutil.copyfileobj(tf.extractfile(entry), out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("panel", choices=DATA)
    p.add_argument("destination", type=Path)
    p.add_argument(
        "--offline", action="store_true", help="Verify pre-downloaded data and extract only LibriSpeech"
    )
    p.add_argument(
        "--check-only", action="store_true", help="Only check existing archives, never download"
    )
    a = p.parse_args()
    a.destination.mkdir(exist_ok=True, parents=True)
    for name, url in DATA[a.panel].items():
        path = a.destination / name
        download(url, path, a.offline or a.check_only)
        print("Verified", name, flush=True)
        if a.panel == "libri" and not a.check_only:
            extract_libri(path)


if __name__ == "__main__":
    main()
