"""Stable source-level offline API. The returned dictionary is the JSON export schema."""

from __future__ import annotations

import tempfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Protocol

from . import audio, engine, models
from .config import Hypothesis, Settings, Word
from .jobs import Cancelled
from .models import Decoder


class Reconciler(Protocol):
    def __call__(
        self, candidates: Sequence[Hypothesis], terms: str
    ) -> tuple[list[Word], list[dict]]: ...


def transcribe(
    source: str | Path,
    settings: Settings | None = None,
    *,
    adapters: Mapping[str, Decoder] | None = None,
    reconcile: Reconciler | None = None,
    progress: Callable[[float, str], None] | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> dict:
    """Process a file offline. Discard temporary media even on exceptions and cancellation.

    Name injected models custom.NAME. A reconciler receives window-relative candidates
    and returns selected words and JSON-serializable audit decisions. Use jobs for durable
    recovery. Hybrid verification is intentionally restricted to CLI and GUI workflows.
    """
    s = Settings.model_validate((settings or Settings()).model_dump())
    if s.mode == "hybrid":
        raise ValueError("transcribe() is local only")
    if s.mode == "adaptive" and (adapters or reconcile):
        raise ValueError("Adaptive needs its profiled models and strategy")
    registered = dict(adapters or {})
    if any(not name.startswith("custom.") for name in registered):
        raise ValueError("Use custom.NAME for injected decoders")
    models.check(s, registered)

    def check():
        if cancelled and cancelled():
            raise Cancelled("Transcription cancelled")

    check()
    with tempfile.TemporaryDirectory(prefix="syllabraid-") as tmp:
        folder = Path(tmp)
        pcm = folder / "input.wav"
        audio.convert(Path(source), pcm, check)
        raw = audio.pcm(pcm)
        try:
            doc = engine.process(
                raw,
                s,
                folder / "work",
                progress or (lambda *_: None),
                check,
                decoders=registered,
                strategy=reconcile,
            )
        finally:
            del raw
    if progress:
        progress(1.0, "Complete")
    return doc
