from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from . import audio, models
from .cloud import Astra, Verifier
from .config import PARAKEET_LANGUAGES, Hypothesis, Settings
from .consensus import finish, mark, reconcile, retry
from .speakers import label


def save(path: Path, data: object) -> None:
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def cleanup(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"(?i)(?<!\w)(?:um+|uh+|erm+)(?!\w)[,.]?", "", text)).strip()


def cues(words: list[dict], clean: bool) -> list[dict]:
    segments = []
    for i, w in enumerate(words):
        prev = words[i - 1] if i else None
        if (
            not prev
            or w.get("speaker") != prev.get("speaker")
            or w["start"] - prev["end"] > 0.8
            or w["end"] - segments[-1]["start"] > 6.5
            or prev["text"].strip().lower() not in {"mr.", "dr.", "mrs.", "ms.", "prof.", "st."}
            and prev["text"].endswith((".", "!", "?", "。", "？", "！"))
        ):
            segments.append(
                {"start": w["start"], "speaker": w.get("speaker"), "first": i, "original": ""}
            )
        seg = segments[-1]
        seg.update(end=w["end"], last=i, original=seg["original"] + w["text"])
    for seg in segments:
        seg["original"] = seg["original"].strip()
        seg["text"] = cleanup(seg["original"]) if clean else seg["original"]
    return segments


def infer(x: np.ndarray, s: Settings, cancel: Callable[[], None]) -> list[Hypothesis]:
    if s.denoise:
        x = audio.reduce_noise(x)
    beam = 1 if s.mode == "fast" else 5
    first = models.decode(s.model, s, x, beam)
    mark(first, s.threshold)
    hypotheses = [first]
    if s.mode == "offline" or s.mode in ("accurate", "hybrid") and retry(first, s.threshold):
        cancel()
        if first.language and (
            (s.second == "parakeet" and first.language not in PARAKEET_LANGUAGES)
            or (s.second == "base.en" and first.language != "en")
        ):
            return hypotheses
        second = models.decode(s.second or s.model, s, x, 5 if s.second else 1, first.language)
        mark(second, s.threshold)
        hypotheses.append(second)
    return hypotheses


def process(
    raw: np.ndarray,
    s: Settings,
    cache: Path,
    progress: Callable[[float, str], None] = lambda f, m: None,
    cancel: Callable[[], None] = lambda: None,
    verifier: Verifier | None = None,
) -> dict:
    cache.mkdir(exist_ok=True, parents=True)
    ledger = cache / "spent.json"
    reserved = read(ledger) if ledger.exists() else 0

    def reserve(amount: int) -> bool:
        nonlocal reserved
        cancel()
        if reserved + amount > int(s.budget * 1_000_000):
            return False
        reserved += amount
        save(ledger, reserved)
        return True

    progress(0.02, "Finding speech")
    plan = cache / "windows.json"
    if not plan.exists():
        save(plan, audio.windows(raw, cancel))
    windows = read(plan)
    words = []
    audit = []
    for index, (a, b) in enumerate(windows):
        cancel()
        progress(0.05 + 0.88 * index / len(windows), f"Transcribing {index + 1} of {len(windows)}")
        checkpoint = cache / f"chunk-{index}.json"
        if checkpoint.exists():
            item = read(checkpoint)
        else:
            left = max(0, a - 8000)
            right = min(len(raw), b + 8000)
            clip = raw[left:right]
            hyps = infer(audio.samples(clip), s, cancel)
            # Each overlapping decode owns tokens by midpoint within its core.
            # Include VAD margins when no adjacent window competes.
            lo = (windows[index - 1][1] + a) // 2 if index else 0
            hi = (b + windows[index + 1][0]) // 2 if index + 1 < len(windows) else len(raw) + 1
            for h in hyps:
                h.words = [w for w in h.words if lo <= w.mid * audio.RATE + left < hi]
            chosen, decisions = reconcile(hyps, s.terms)
            report = {}
            if s.mode == "hybrid" and s.consent and decisions:
                context = "".join(w["text"] for w in words[-35:])
                votes, report = (verifier or Astra()).verify(
                    clip, hyps, decisions, context, s.terms, reserve
                )
                if votes:
                    chosen, decisions = reconcile(hyps, s.terms, votes)
            offset = left / audio.RATE
            absolute = [replace(w, start=w.start + offset, end=w.end + offset) for w in chosen]
            item = {
                "words": finish(absolute, max(lo, left) / audio.RATE, min(hi, right) / audio.RATE),
                "audit": {
                    "offset": offset,
                    "end": right / audio.RATE,
                    "language": hyps[0].language or hyps[-1].language,
                    "candidates": [asdict(h) for h in hyps],
                    "decisions": decisions,
                    "cloud": report,
                },
            }
            save(checkpoint, item)
        words.extend(item["words"])
        audit.append(item["audit"])
    cancel()
    if s.speakers:
        progress(0.94, "Grouping speakers")
    turns = label(raw, words, s.speakers, cancel)
    segments = cues(words, s.clean)
    return {
        "duration": len(raw) / audio.RATE,
        "settings": s.model_dump(),
        "segments": segments,
        "words": words,
        "audit": audit,
        "turns": turns,
        "reserved_usd": reserved / 1e6,
    }
