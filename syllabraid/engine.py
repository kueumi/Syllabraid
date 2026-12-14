from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from . import adaptive, audio, models, review, routing
from .cloud import Astra, Verifier
from .config import Hypothesis, Settings, languages_for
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


def infer(x: np.ndarray, s: Settings, cancel: Callable[[], None], decoders=None) -> list[Hypothesis]:
    def decode(name, beam, language=None):
        if decoders and name in decoders:
            return decoders[name].decode(x, s.language or language, beam, s.terms)
        if language is None:
            return models.decode(name, s, x, beam)
        return models.decode(name, s, x, beam, language)

    if s.denoise:
        x = audio.reduce_noise(x)
    beam = 1 if s.mode == "fast" else 5
    first = decode(s.model, beam)
    mark(first, s.threshold)
    hypotheses = [first]
    if s.mode == "offline" or s.mode in ("accurate", "hybrid") and retry(first, s.threshold):
        cancel()
        language = s.language or first.language
        codes = languages_for(s.second) if s.second else None
        # An automatic Parakeet decode has no language ID in this adapter.
        if codes is not None and (
            (language and language not in codes)
            or (not language and s.second in ("base.en", "parakeet"))
        ):
            return hypotheses
        second = decode(s.second or s.model, 5 if s.second else 1, first.language)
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
    decoders: dict[str, models.Decoder] | None = None,
    strategy: Callable | None = None,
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
    allocation = None
    adaptive_mode = s.mode == "adaptive"
    if adaptive_mode:
        allocation, routes = adaptive.first_pass(raw, windows, s, cache, progress, cancel)
    merge = strategy or reconcile
    for index, (a, b) in enumerate(windows):
        cancel()
        progress(
            (0.88 + 0.05 * index / len(windows))
            if adaptive_mode
            else (0.05 + 0.88 * index / len(windows)),
            f"Aligning {index + 1} of {len(windows)}"
            if adaptive_mode
            else f"Transcribing {index + 1} of {len(windows)}",
        )
        checkpoint = cache / f"chunk-{index}.json"
        if checkpoint.exists():
            item = read(checkpoint)
        else:
            bounds = adaptive.clip_bounds(windows, index, len(raw))
            left, right, lo, hi = bounds
            clip = raw[left:right]
            risk = {}
            if adaptive_mode:
                hyps, chosen, decisions, risk = adaptive.chosen(cache, index, routes[index], bounds)
            else:
                x = audio.samples(clip)
                hyps = infer(x, s, cancel, decoders)
                # Fast can use a fitted risk model without installing the other recognizer.
                if (
                    s.mode == "fast"
                    and s.language == "en"
                    and not s.denoise
                    and s.model in ("tiny", "parakeet")
                    and strategy is None
                    and hyps[0].runtime in ("cpu/int8", "cpu/int8_float32")
                ):
                    risk = routing.estimate(
                        hyps[0], len(x) / audio.RATE, routing.acoustics(x), routing.profile()
                    )
                for h in hyps:
                    keep = [lo <= w.mid * audio.RATE + left < hi for w in h.words]
                    if risk:
                        risk["word_error"] = [
                            v for v, ok in zip(risk["word_error"], keep, strict=True) if ok
                        ]
                    h.words = [w for w, ok in zip(h.words, keep, strict=True) if ok]
                chosen, decisions = merge(hyps, s.terms)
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
                    "language_source": "declared"
                    if s.language
                    else "fixed"
                    if s.model == "base.en"
                    else "detected"
                    if hyps[0].language or hyps[-1].language
                    else "unknown",
                    "candidates": [asdict(h) for h in hyps],
                    "decisions": decisions,
                    "cloud": report,
                },
            }
            if risk:
                for word, p in zip(item["words"], risk.pop("word_error"), strict=True):
                    word["error_probability"] = p
                    if p >= 0.20:
                        word["flags"].append("estimated error risk")
                item["audit"]["risk"] = risk
            if adaptive_mode:
                item["audit"]["routing"] = routes[index]
            save(checkpoint, item)
        words.extend(item["words"])
        audit.append(item["audit"])
    cancel()
    if s.speakers:
        progress(0.94, "Grouping speakers")
    turns = label(raw, words, s.speakers, cancel)
    review.anomalies(words, raw)
    matches = review.terminology(words, s.glossary)
    reported = {r.get("language") for r in audit}
    english = reported == {"en"} and s.language in (None, "en")
    clean = s.clean and english
    segments = cues(words, clean)
    return {
        "duration": len(raw) / audio.RATE,
        "settings": {**s.model_dump(), "clean": clean},
        "cleanup_requested": s.clean,
        "segments": segments,
        "schema_version": "1.1",
        "allocation": allocation,
        "terminology": matches,
        "review": review.queue(words, segments, s.review_seconds),
        "words": words,
        "audit": audit,
        "turns": turns,
        "reserved_usd": reserved / 1e6,
    }
