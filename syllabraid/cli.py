from __future__ import annotations

import argparse
import json
import logging
import sys
import threading
import webbrowser
from pathlib import Path

from pydantic import ValidationError

from . import jobs, models
from .config import Settings
from .exports import FORMATS, export


class Formatter(logging.Formatter):
    def format(self, record):
        return json.dumps(
            {"level": record.levelname, "message": record.getMessage(), "time": self.formatTime(record)}
        )


def main() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(Formatter())
    logging.basicConfig(handlers=[handler], level=logging.WARNING)
    p = argparse.ArgumentParser(prog="syllabraid")
    subs = p.add_subparsers(dest="command", required=True)
    gui = subs.add_parser("gui")
    gui.add_argument("--port", type=int, default=8765)
    gui.add_argument("--no-browser", action="store_true")
    subs.add_parser("jobs")
    subs.add_parser("models")
    ins = subs.add_parser("install")
    ins.add_argument("names", nargs="+", choices=[*models.ASR, "speakers"])
    work = subs.add_parser("transcribe")
    work.add_argument("files", type=Path, nargs="+")
    work.add_argument("--config", type=Path)
    work.add_argument(
        "--glossary", type=Path, help="UTF-8 dictionary, one term per line, optional | aliases"
    )
    work.add_argument(
        "--effort", type=float, help="Adaptive CPU budget fraction, 0 to 1 (default 0.75)"
    )
    work.add_argument(
        "--reserve", type=float, help="Fraction of extra budget for confidence-based retries"
    )
    work.add_argument(
        "--review-seconds", type=float, help="Maximum review cue duration (default 120 seconds)"
    )
    work.add_argument("--mode", choices=["fast", "accurate", "offline", "hybrid", "adaptive"])
    for name, typ in (
        ("model", str),
        ("second", str),
        ("language", str),
        ("threads", int),
        ("precision", str),
        ("device", str),
        ("terms", str),
        ("threshold", float),
        ("budget", float),
        ("speakers", int),
    ):
        work.add_argument("--" + name, type=typ)
    for flag in ("clean", "denoise", "consent"):
        work.add_argument("--" + flag, action="store_true", default=None)
    resume = subs.add_parser("resume")
    resume.add_argument("id")
    resume.add_argument(
        "--consent", action="store_true", help="Reconfirm paid uploads for a Hybrid job"
    )
    for cmd in [work, resume]:
        cmd.add_argument("--out", type=Path, default=Path("."))
        cmd.add_argument("--format", nargs="+", choices=FORMATS, default=["txt", "json"])
    a = p.parse_args()
    if a.command == "gui":
        import uvicorn

        from .server import app

        if not a.no_browser:
            threading.Timer(1.5, webbrowser.open, args=(f"http://127.0.0.1:{a.port}",)).start()
        uvicorn.run(app, host="127.0.0.1", port=a.port, access_log=False)
    elif a.command == "jobs":
        for j in jobs.all_jobs():
            print(j["id"], j["status"], j["name"])
    elif a.command == "models":
        for n in [*models.ASR, "speakers"]:
            print(n, "installed" if models.installed(n) else "available")
    elif a.command == "install":
        for n in a.names:
            models.install(n)
    else:
        a.out.mkdir(parents=True, exist_ok=True)
        if a.command == "transcribe":
            try:
                params = json.loads(a.config.read_text(encoding="utf-8-sig")) if a.config else {}
                if not isinstance(params, dict):
                    p.error("Settings must be a JSON object")
                params.pop("consent", None)
                params.update(
                    {k: v for k, v in vars(a).items() if k in Settings.model_fields and v is not None}
                )
                if a.glossary:
                    params["glossary"] = [
                        line.strip()
                        for line in a.glossary.read_text(encoding="utf-8-sig").splitlines()
                        if line.strip()
                    ]
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                p.error(f"Cannot read config or glossary ({exc})")
            try:
                s = Settings(**params)
            except ValidationError as exc:
                p.error(exc.errors()[0]["msg"])
            files = a.files
        else:
            files = [None]
        failed = False
        for file in files:
            try:
                if file:
                    with file.open("rb") as source:
                        uid = jobs.create(file.name, source, s)
                    stem = file.stem
                else:
                    uid = a.id
                    jobs.resume(uid, consent=a.consent)
                    stem = uid
                print(f"Job {uid}", file=sys.stderr, flush=True)
                doc = jobs.run(
                    uid, lambda j: print(f"{j['progress']:.0%} {j['stage']}", file=sys.stderr)
                )
                for fmt in a.format:
                    target = a.out / f"{stem}.{fmt}"
                    if target.exists():
                        target = a.out / f"{stem}-{uid}.{fmt}"
                    with target.open("x", encoding="utf-8", newline="") as f:
                        f.write(export(doc, fmt))
                    print(target)
            except KeyboardInterrupt:
                raise SystemExit(130)
            except Exception as e:  # noqa: BLE001 - isolate files in a batch
                print(f"{type(e).__name__}: {e}", file=sys.stderr)
                failed = True
        if failed:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
