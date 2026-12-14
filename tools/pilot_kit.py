"""Build a facilitator kit from a verified pilot folder. Never glob local study files."""

import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

FILES = [
    "README.md",
    "CONSENT.md",
    "QUESTIONNAIRE.md",
    "observations.csv",
    "timer.html",
    "pilot.py",
    "ATTRIBUTION.md",
]


def kit(folder, destination):
    sources = {"LICENSE": Path("LICENSE"), **{k: Path("study") / k for k in FILES}}
    for key in "AB":
        for suffix in [
            ".wav",
            "-ordinary.json",
            "-assisted.json",
            "-reference.txt",
            "-provenance.json",
        ]:
            name = key + suffix
            sources["facilitator/" + name] = folder / name
    with ZipFile(destination, "x") as z:
        hashes = []
        for name, path in sources.items():
            data = path.read_bytes()
            if name == "observations.csv" and len(data.splitlines()) != 1:
                raise ValueError("Use the empty template")
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
            hashes.append(hashlib.sha256(data).hexdigest() + "  " + name)
        z.writestr(ZipInfo("SHA256SUMS"), "\n".join(hashes) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    kit(a.folder, a.destination)
