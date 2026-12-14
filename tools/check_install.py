"""Install built packages outside the checkout, exercise the demo and check file ownership."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path


def verify(dist: Path, offline: bool):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = dict(
            os.environ, SYLLABRAID_HOME=str(root / "library"), UV_LINK_MODE="copy", HF_HUB_OFFLINE="1"
        )
        env.pop("PYTHONPATH", None)
        env.pop("VIRTUAL_ENV", None)

        def call(*cmd):
            return subprocess.check_output(cmd, env=env, cwd=root, text=True, encoding="utf8")

        for folder, pattern in (("wheel", "*.whl"), ("source", "*.tar.gz")):
            packages = sorted(dist.glob(pattern))
            if len(packages) != 2:
                raise SystemExit("Use a folder with exactly two wheel and source pairs")
            app, proof = packages
            bindir = root / folder / ("Scripts" if os.name == "nt" else "bin")
            python = bindir / ("python.exe" if os.name == "nt" else "python")
            cli = bindir / ("syllabraid-proof.exe" if os.name == "nt" else "syllabraid-proof")

            def pip(action, *args, python=python):
                return call(
                    "uv", "pip", action, "--python", python, *(["--offline"] if offline else []), *args
                )

            start = time.perf_counter()
            call("uv", "venv", "--python", "3.12", folder)
            pip("install", "--no-deps", proof)
            demo = json.loads(call(cli, "--demo", "--json"))
            assert demo["plan"]["queue"] and demo["plan"]["charged_seconds"] <= 4
            print(
                folder,
                "fresh venv through first queue (s)",
                round(time.perf_counter() - start, 3),
                flush=True,
            )
            call(
                python,
                "-I",
                "-c",
                "import sys,syllabraid_proof; assert 'syllabraid' not in sys.modules",
            )
            pip("install", app, proof)
            pip("check")
            call(python, "-I", "-m", "syllabraid", "models")
            call(
                python,
                "-I",
                "-c",
                """import syllabraid as app, syllabraid_proof as proof
from syllabraid.proof import completed,session,Operation
from syllabraid.engine import read
from syllabraid.jobs import path
from syllabraid.exports import FORMATS,export
from importlib.metadata import version
assert version('syllabraid')==app.__version__==version('syllabraid-proof')==proof.__version__
job=completed('sample')
data=session(job,Operation())
assert data['plan']['queue'] and data['quality']['profile'].endswith('-text')
doc=read(path(job)/'result.json')
assert len(FORMATS)==6 and all(export(doc,kind) for kind in FORMATS)
""",
            )
            pip("uninstall", "syllabraid")
            assert "eigenvalue" in call(cli, "--demo")
            print(folder, "application demo, six exports and independent uninstall passed", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dist", type=Path)
    p.add_argument("--offline", action="store_true")
    args = p.parse_args()
    verify(args.dist.resolve(), args.offline)
