import itertools
import json
from pathlib import Path

import numpy as np
import pytest

from syllabraid import audio, engine, models
from syllabraid.config import Hypothesis, Settings, Word, render
from syllabraid.consensus import align, finish, mark, reconcile, retry
from syllabraid.exports import FORMATS, export, timestamp

SAMPLE = Path(__file__).parents[1] / "syllabraid/web/sample.flac"


def candidate(line, p=0.95, name="demo"):
    return Hypothesis(name, [Word(" " + w, i, i + 1, p) for i, w in enumerate(line.split())], "en")


def test_insert_delete_align():
    a, b = candidate("how are you today"), candidate("how are you")
    assert align(a.words, b.words)[-1] == (3, None)
    assert align([], b.words) == [(None, i) for i in range(3)]
    chosen, decisions = reconcile([a, b])
    assert render(chosen) == "how are you today"
    assert decisions[0]["options"] == ["today", ""]
    assert chosen[-1].flags == ["disputed"]
    assert not a.words[-1].flags


def test_selective():
    h = candidate("very very very quiet")
    mark(h, 0.78)
    assert retry(h, 0.78)
    assert "loop" in h.words[0].flags
    assert retry(candidate("", 0.8), 0.78)
    assert not retry(candidate("confident words"), 0.78)
    assert retry(candidate("oh", 0.3), 0.78)


def test_ambiguity_and_evidence():
    a, b = candidate("it is whale"), candidate("it is well")
    x, d = reconcile([a, b])
    assert render(x) == "it is whale" and x[-1].flags and d[0]["support_b"] == 0.5
    a.words[-1].confidence = 0.06
    x, d = reconcile([a, b])
    assert render(x) == "it is well"
    assert render(reconcile([a, b], votes={0: {"choice": "A", "confidence": 0.95}})[0]) == "it is whale"
    a.words[2].confidence = 0.91
    assert render(reconcile([a, b], "well")[0]) == "it is well"


def test_times():
    out = finish([Word("a", -1, 0.9, 0.6), Word("b", 0.4, 0.6, 0.8), Word("c", 1.0, 3.0, 0.4)], 0, 2)
    assert out[0]["start"] == 0
    assert out[1]["start"] == out[1]["end"] == 0.9
    assert out[-1]["end"] == 2
    assert timestamp(59.9998, True) == "00:01:00,000"


def test_audio(tmp_path):
    path = tmp_path / "clip.wav"
    audio.convert(SAMPLE, path)
    x = audio.pcm(path)
    assert len(x) == 93680
    assert audio.windows(x, lambda: None)
    quiet = np.zeros(3 * audio.RATE, dtype="<i2")
    assert not audio.windows(quiet, lambda: None)
    assert np.isfinite(audio.reduce_noise(audio.samples(x))).all()


def test_long_window(monkeypatch):
    monkeypatch.setattr(
        "faster_whisper.vad.get_speech_timestamps", lambda x, opts: [{"start": 0, "end": len(x)}]
    )
    x = np.ones(280 * audio.RATE, dtype="<i2")
    intervals = audio.windows(x, lambda: None)
    assert max(b - a for a, b in intervals) <= 22 * audio.RATE
    assert sum(b - a for a, b in intervals) == len(x)
    assert all(a[1] == b[0] for a, b in itertools.pairwise(intervals))


def test_checkpoint(monkeypatch, tmp_path):
    monkeypatch.setattr(audio, "windows", lambda x, c: [(0, 16000), (16000, 32000)])
    calls = []

    def decoder(*args):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("interrupted")
        h = candidate("yes")
        h.words[0].start = 0.4
        return h

    monkeypatch.setattr(models, "decode", decoder)
    raw = np.ones(32000, dtype="<i2")
    s = Settings(mode="fast")
    with pytest.raises(RuntimeError):
        engine.process(raw, s, tmp_path)
    result = engine.process(raw, s, tmp_path)
    assert len(calls) == 3
    assert len(result["words"]) == 2
    assert all(w["text"] == " yes" for w in result["words"])


@pytest.mark.parametrize("fmt", FORMATS)
def test_exports(fmt):
    doc = {
        "settings": {"clean": False},
        "segments": [{"start": 0.1, "end": 1.55, "text": "=1+1", "speaker": None}],
    }
    text = export(doc, fmt)
    if fmt == "csv":
        assert "'=1+1" in text
    if fmt == "vtt":
        assert text.startswith("WEBVTT\n\n00:00:00.100")
    if fmt == "srt":
        assert "00:00:00,100 --> 00:00:01,550" in text
    if fmt == "json":
        assert json.loads(text) == doc
    assert "=1+1" in text


def test_clean_is_non_destructive():
    words = finish(candidate("Um, Mr. Quilter").words, 0, 3)
    seg = engine.cues(words, True)[0]
    assert seg["text"] == "Mr. Quilter" and seg["original"] == "Um, Mr. Quilter"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"mode": "hybrid"},
        {"mode": "hybrid", "consent": True},
        {"mode": "hybrid", "budget": 3},
        {"consent": True},
        {"model": "../oops"},
        {"budget": float("nan")},
        {"threads": -1},
        {"model": "base.en", "language": "fr"},
        {"model": "parakeet"},
    ],
)
def test_config(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


def test_unsupported_language(monkeypatch):
    with pytest.raises(ValueError):
        Settings(model="parakeet", mode="fast", language="zh")

    def first(*args):
        assert args[0] == "base"
        return Hypothesis("base/5", [Word("一", 0.02, 0.2, 0.4)], "zh")

    monkeypatch.setattr(models, "decode", first)
    assert (
        len(engine.infer(np.zeros(500), Settings(mode="offline", second="parakeet"), lambda: None)) == 1
    )


def test_auto_fallback(monkeypatch):
    models._cuda_failed.clear()
    devices = []

    class Fake:
        def decode(self, *args):
            return candidate("ok")

    def fail_gpu(name, device, precision, threads):
        devices.append(device)
        if device == "cuda":
            raise RuntimeError("unavailable")
        return Fake()

    fail_gpu.cache_clear = lambda: None
    monkeypatch.setattr(models, "load", fail_gpu)
    monkeypatch.setattr(models, "cuda_available", lambda: True)
    for _ in range(2):
        models.decode("tiny", Settings(), np.zeros(500), 1)
    assert devices == ["cuda", "cpu", "cpu"]
    models._cuda_failed.clear()


def test_modes_count(monkeypatch):
    calls = []

    def fake(name, s, x, beam, *rest):
        calls.append((name, beam))
        return candidate("likely", 0.98)

    monkeypatch.setattr(models, "decode", fake)
    for mode in ["fast", "accurate", "offline", "offline"]:
        engine.infer(
            np.zeros(8000),
            Settings(mode=mode, second="tiny" if len(calls) == 4 else None),
            lambda: None,
        )
    assert calls == [("base", 1), ("base", 5), ("base", 5), ("base", 1), ("base", 5), ("tiny", 5)]


def test_overlap_ownership(monkeypatch, tmp_path):
    monkeypatch.setattr(audio, "windows", lambda *args: [(0, 16000), (16000, 32000)])
    takes = iter(
        [
            [Word(" before", 0.7, 0.9, 0.99), Word(" after", 1.1, 1.3, 0.99)],
            [Word(" before", 0.2, 0.4, 0.99), Word(" after", 0.6, 0.8, 0.99)],
        ]
    )
    monkeypatch.setattr(models, "decode", lambda *args: Hypothesis("demo", next(takes)))
    doc = engine.process(np.zeros(32000, dtype="<i2"), Settings(mode="fast"), tmp_path)
    assert doc["segments"][0]["text"] == "before after"
    assert doc["words"][1]["start"] == 1.1
