"""Persistent job directories shared by the GUI and CLI."""

from __future__ import annotations

import logging
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import BinaryIO

from filelock import FileLock, Timeout

from . import audio, cloud, engine, models
from .config import Settings, home
from .engine import read, save


def job_lock(p: Path) -> FileLock:
    # Keep the handle outside the directory so Windows can rename it on deletion.
    return FileLock(p.parent / f".{p.name}.lock", timeout=0)


class Cancelled(Exception):
    pass


def path(uid: str) -> Path:
    if not re.fullmatch("[a-f0-9]{32}", uid):
        raise ValueError("Invalid job ID")
    p = home() / "jobs" / uid
    if p.is_symlink() or not (p / "state.json").is_file():
        raise FileNotFoundError("Job not found")
    return p


def display_name(name: str) -> str:
    """Display a leaf name only, including when the client uses a different OS."""
    leaf = name.replace("\\", "/").rsplit("/", 1)[-1]
    return "".join(c for c in leaf if c.isprintable())[:240] or "Recording"


def create(name: str, source: BinaryIO, s: Settings) -> str:
    if s.mode == "hybrid":
        cloud.require_enabled()
    models.check(s)
    home().mkdir(parents=True, mode=0o700, exist_ok=True)
    uid = uuid.uuid4().hex
    p = home() / "jobs" / uid
    p.mkdir(parents=True, mode=0o700)
    try:
        with (p / "original").open("wb") as f:
            shutil.copyfileobj(source, f, 2**20)
        save(
            p / "state.json",
            {
                "id": uid,
                "name": display_name(name),
                "created": time.time(),
                "status": "queued",
                "progress": 0,
                "stage": "Queued",
                "eta": None,
                "settings": s.model_dump(),
            },
        )
    except BaseException:
        shutil.rmtree(p)
        raise
    return uid


def all_jobs() -> list[dict]:
    states = []
    for state in (home() / "jobs").glob("*/state.json"):
        if state.parent.is_symlink() or state.is_symlink():
            continue
        try:
            item = read(state)
            if item["status"] == "running":
                try:
                    with job_lock(state.parent):
                        item = read(state)
                        if item["status"] == "running":
                            item.update(status="interrupted", stage="Interrupted")
                except Timeout:
                    pass
            states.append(item)
        except FileNotFoundError:
            pass
    return sorted(states, key=lambda s: s["created"], reverse=True)


def run(uid: str, notify=lambda state: None) -> dict:
    p = path(uid)
    with job_lock(p):
        state = read(p / "state.json")
        if state["status"] == "done":
            return read(p / "result.json")
        s = Settings(**state["settings"])
        if s.mode == "hybrid":
            cloud.require_enabled()
        start = time.monotonic()

        def check():
            if (p / "cancel").exists():
                raise Cancelled()

        def update(fraction: float, message: str):
            elapsed = time.monotonic() - start
            state.update(
                status="running",
                stage=message,
                progress=fraction,
                eta=round(elapsed * (1 - fraction) / fraction) if fraction > 0.05 else None,
            )
            save(p / "state.json", state)
            notify(state)

        try:
            update(0.005, "Decoding audio")
            check()
            models.check(s)
            wav = p / "audio.wav"
            if not wav.exists():
                audio.convert(p / "original", wav, check)
            (p / "original").unlink(missing_ok=True)
            doc = engine.process(audio.pcm(wav), s, p / "cache", update, check)
            check()
            save(p / "result.json", doc)
            state.update(
                status="done",
                progress=1,
                stage="Complete",
                duration=doc["duration"],
                eta=0,
                reserved_usd=doc["reserved_usd"],
                flags=sum(bool(w["flags"]) for w in doc["words"]),
            )
            save(p / "state.json", state)
            return doc
        except (Cancelled, KeyboardInterrupt):
            state.update(status="cancelled", stage="Cancelled")
            save(p / "state.json", state)
            raise
        except Exception as exc:
            logging.getLogger(__name__).error("job_failed id=%s error=%s", uid, type(exc).__name__)
            state.update(
                status="failed", stage=f"{type(exc).__name__}. Check audio, model files and device."
            )
            save(p / "state.json", state)
            raise


def resume(uid: str, *, consent: bool = False) -> None:
    p = path(uid)
    with job_lock(p):
        state = read(p / "state.json")
        if state["status"] == "done":
            raise ValueError("Already completed")
        if state["settings"]["mode"] == "hybrid":
            cloud.require_enabled()
            if not consent:
                raise ValueError("Confirm upload consent again to resume a Hybrid job")
        (p / "cancel").unlink(missing_ok=True)
        state.update(stage="Queued", status="queued")
        save(p / "state.json", state)
