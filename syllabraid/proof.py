"""Local review sessions. Cue edits and progress share one atomic commit."""

from __future__ import annotations

import shutil
import time
import uuid
from bisect import bisect_left
from pathlib import Path
from typing import BinaryIO, Literal

from fastapi import HTTPException
from filelock import FileLock
from pydantic import BaseModel, ConfigDict, Field

from syllabraid_proof import __version__, advance, analyze, inspect_text, parse, plan, replan

from . import audio, engine, jobs
from .config import Settings, home
from .engine import read, save

Method = Literal["auto", "exact"]
# Roughly 61 MiB for the byte traceback, plus Python data and rolling score rows.
EXACT_CELLS = 64_000_000


def _options(method: Method) -> dict:
    return {"method": "exact", "max_cells": EXACT_CELLS} if method == "exact" else {}


class Edit(BaseModel):
    index: int = Field(ge=0)
    text: str = Field(max_length=10000)


class Operation(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    action: Literal["open", "configure", "save", "skip", "reset"] = "open"
    revision: int | None = Field(None, ge=0)
    seconds: float | None = Field(None, ge=0, le=86400)
    importance: bool = False
    method: Method = "auto"
    switch_seconds: float = Field(0, ge=0, le=30)
    position: int = Field(0, ge=0)
    changes: list[Edit] = Field(default_factory=list, max_length=5000)
    corrected: bool = False


def checklist(
    data: bytes, fmt: str, glossary: list[str], seconds: float, estimate: bool, method: Method = "auto"
) -> dict:
    """One-shot review without a recording. Keep no result or job on disk."""
    if fmt == "txt":
        return inspect_text(data.decode("utf-8-sig"), glossary=glossary)
    words = parse(data, fmt, max_words=200_000)
    if not words:
        raise ValueError("Empty transcript")
    doc = analyze(words, glossary=glossary, estimate=estimate, language="en" if estimate else None)
    selected = plan(doc, seconds, importance=float(bool(glossary)), **_options(method))
    return {"mode": "timed", "plan": selected, "quality": doc["quality"]}


def _import(
    source: BinaryIO, data: bytes, p: Path, fmt: str, glossary: list[str], estimate: bool
) -> dict:
    words = parse(data, fmt, max_words=200_000)
    if not words or len(words) > 200000:
        raise ValueError("Import 1–200,000 timed words")
    with (p / "original").open("wb") as f:
        shutil.copyfileobj(source, f, 2**20)
    audio.convert(p / "original", p / "audio.wav")
    (p / "original").unlink()
    seconds = len(audio.pcm(p / "audio.wav")) / audio.RATE
    if words[-1]["end"] > seconds + 0.001:
        raise ValueError(
            "The last word ends after this recording. Check the transcript and audio pair."
        )
    for w in words:
        w["text"] = ("" if w.get("join_left") else " ") + w["text"]
        w["flags"] = ["approximate"] if w["approximate"] else []
        if w["confidence"] is not None and w["confidence"] < 0.7:
            w["flags"].append("low")
    settings = Settings(
        mode="fast",
        model="custom.imported",
        language="en" if estimate else None,
        glossary=glossary,
        review_seconds=round(min(120, seconds * 0.1), 1),
    )
    return {
        "schema_version": "1.1",
        "imported": True,
        "estimate": estimate,
        "words": words,
        "segments": engine.cues(words, False),
        "settings": settings.model_dump(),
        "duration": seconds,
        "audit": [],
        "review": [],
        "turns": [],
        "terminology": [],
        "allocation": None,
        "reserved_usd": 0,
    }


def completed(
    name: str,
    source: BinaryIO | None = None,
    data: bytes = b"",
    *,
    fmt: str = "auto",
    glossary: list[str] | None = None,
    estimate: bool = False,
) -> str:
    """Install the bundled example or a local transcript pair, without checking for ASR models."""
    base = home()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    uid = uuid.uuid4().hex
    p = base / "jobs" / uid
    p.mkdir(parents=True, mode=0o700)
    try:
        if source is None:
            web = Path(__file__).parent / "web"
            audio.convert(web / "proof.flac", p / "audio.wav")
            doc = read(web / "proof.json")
        else:
            doc = _import(source, data, p, fmt, glossary or [], estimate)
        save(p / "result.json", doc)
        save(
            p / "state.json",
            {
                "id": uid,
                "name": jobs.display_name(name),
                "created": time.time(),
                "status": "done",
                "progress": 1,
                "stage": "Complete",
                "duration": doc["duration"],
                "eta": 0,
                "reserved_usd": 0,
                "flags": sum(bool(w["flags"]) for w in doc["words"]),
                "settings": doc["settings"],
            },
        )
    except BaseException:
        shutil.rmtree(p)
        raise
    return uid


def _evidence(p, doc):
    cache = p / f"proof-{__version__}-lang1.json"
    if cache.is_file():
        return read(cache)
    s = doc["settings"]
    glossary = list(s.get("glossary", []))
    if doc.get("demo"):
        glossary.extend(
            [
                "Birket Foster | Birk and Foster's",
                "Linnell's | Lennils",
                "Leighton's | Latins",
                "shampooer | shampoo or",
            ]
        )
    langs = {r.get("language") for r in doc["audit"]}
    english = (langs == {"en"} or (not langs and s.get("language") == "en")) and s.get("language") in (
        None,
        "en",
    )
    report = analyze(
        doc["words"],
        duration=doc["duration"],
        estimate=english and doc.get("estimate", True),
        language="en" if english else "und",
        glossary=glossary,
    )
    for w in report["words"]:
        flags = doc["words"][w["source_index"]].get("flags", [])
        if "disputed" in flags or "possible omission" in flags:
            w["disputed"] = True
            w["reasons"].append("Models disagree" if "disputed" in flags else "Possible omission")
    report["quality"]["disagreements"] = sum(w["disputed"] for w in report["words"])
    save(cache, report)
    return report


def _queue(report, state, segments):
    plan = replan(
        report,
        state["seconds"],
        state,
        importance=float(state["importance"]),
        disagreement_bonus=0.5,
        switch_seconds=state.get("switch_seconds", 0),
        **_options(state.get("method", "auto")),
    )
    ends = [s["last"] for s in segments]
    words = report["words"]
    for clip in plan["queue"]:
        ix = clip["indices"]

        def cue(i):
            return bisect_left(ends, words[i]["source_index"])

        clip["first"] = cue(ix[0])
        clip["last"] = cue(ix[-1])
        clip["cue"] = cue(clip["focus"])
        focal = words[clip["focus"]]
        clip["target"] = focal["text"]
        clip["emitted"] = focal["emitted"]
        clip["deletion"] = focal["deletion"]
        clip["suggestions"] = [s for i in ix for s in words[i]["suggestions"]][:4]
        clip["original"] = [
            ("" if words[i].get("join_left") or i == ix[0] else " ") + words[i]["text"] for i in ix
        ]
        clip["highlight"] = ix.index(clip["focus"])
    return plan


def session(uid: str, op: Operation) -> dict:
    p = jobs.path(uid)
    with FileLock(p / "edit.lock"):
        doc = read(p / "result.json")
        rev = doc.get("revision", 0)
        if op.action != "open" and op.revision != rev:
            raise HTTPException(409, "This transcript changed. Close and reopen review before editing.")
        if (op.changes or op.corrected) and op.action != "save":
            raise HTTPException(422, "Only Save can modify text")
        report = _evidence(p, doc)
        state = doc.get(
            "proofreading",
            {
                "seconds": min(doc["duration"], doc["settings"].get("review_seconds", 120)),
                "importance": bool(doc.get("imported") and doc["settings"].get("glossary")),
            },
        )
        segments = doc["segments"]
        # One immutable plan per revision. A stale cache is discarded after a manual edit
        # or upgrade. Never take clip bounds, indices or costs from the client.
        cache = p / f"queue-{__version__}-lang1.json"

        def current():
            if cache.is_file():
                record = read(cache)
                if record["revision"] == rev:
                    return record["plan"]
            return _queue(report, state, segments)

        if op.action == "configure":
            if op.seconds is None:
                raise HTTPException(422, "Choose a listening budget")
            state.update(
                seconds=op.seconds,
                importance=op.importance,
                switch_seconds=op.switch_seconds,
                method=op.method,
            )
        elif op.action == "reset":
            state = {
                "seconds": state["seconds"],
                "importance": state["importance"],
                "switch_seconds": state.get("switch_seconds", 0),
                "method": state.get("method", "auto"),
            }
        elif op.action in ("save", "skip"):
            items = current()["queue"]
            if op.position >= len(items):
                raise HTTPException(422, "Unknown passage")
            clip = items[op.position]
            updated = set()
            for edit in op.changes:
                if not clip["first"] <= edit.index <= clip["last"] or edit.index in updated:
                    raise HTTPException(422, "Edit outside the current passage")
                if edit.text != segments[edit.index]["text"]:
                    segments[edit.index].update(text=edit.text, edited=True)
                    updated.add(edit.index)
            if op.corrected and clip["cue"] not in updated:
                raise HTTPException(422, "Edit the highlighted word’s cue before marking it corrected.")
            state.update(
                advance(
                    report,
                    state,
                    clip,
                    corrected=clip["focus"] if op.corrected else None,
                    skip=op.action == "skip",
                )
            )
        result = current() if op.action == "open" else _queue(report, state, segments)
        if op.action != "open":
            rev += 1
            doc.update(proofreading=state, revision=rev)
            save(p / "result.json", doc)
        if op.action != "open" or not cache.is_file():
            # Cache is optional. Failed writes must never turn a committed save into an error.
            try:
                save(cache, {"revision": rev, "plan": result})
            except OSError:
                pass
        return {
            "plan": result,
            "method": state.get("method", "auto"),
            "revision": rev,
            "quality": report["quality"],
            "progress": {
                k: state.get(k, 0) for k in ["seconds", "importance", "completed", "skipped", "spent"]
            },
            "segments": [{"text": s["text"], "start": s["start"]} for s in segments],
        }
