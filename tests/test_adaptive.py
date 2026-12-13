import json
import os
import random
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pytest

from benchmarks.assess import reliability
from benchmarks.learn import labels, train
from syllabraid import (
    Cancelled,
    Hypothesis,
    Settings,
    Word,
    adaptive,
    audio,
    cli,
    engine,
    export,
    models,
    review,
    routing,
    transcribe,
)

SAMPLE = Path(__file__).parents[1] / "syllabraid/web/sample.flac"


def test_allocation():
    rng = random.Random(31)
    for _ in range(100):
        costs = [rng.uniform(0.01, 2) for _ in range(7)]
        gains = [rng.uniform(-1, 3) for _ in costs]
        budget = rng.uniform(0, 8)
        chosen = routing.allocate(costs, gains, budget)
        assert sum(costs[i] for i in chosen) <= budget + 1e-8
        optimal = max(
            sum(gains[j] for j in indices)
            for n in range(len(costs) + 1)
            for indices in combinations(range(len(costs)), n)
            if sum(costs[j] for j in indices) <= budget
        )
        assert sum(gains[i] for i in chosen) >= optimal / 2
        quotes = [routing.Quote(1, c, 1.2, g) for c, g in zip(costs, gains, strict=True)]
        for share in (0, 0.5, 1):
            names, limit, remaining = routing.plan(quotes, rng.random(), share)
            selected = routing.rescue(quotes, names, [{"recoverable": g} for g in gains], remaining)
            assert all(names[i] == "tiny" for i in selected)
            assert (
                sum(getattr(q, n) for q, n in zip(quotes, names, strict=True)) + len(selected) * 1.2
                <= limit + 1e-8
            )
        assert routing.plan(quotes, 1)[0] == ["parakeet"] * len(quotes)


def test_clip_features_and_calibration():
    for n in (0, 120, 500, 16000):
        f = routing.acoustics(np.zeros(n))
        assert np.isfinite(f).all()
        p = routing.profile()
        h = Hypothesis("tiny/1", [Word(" I", 0, 0.1, 0), Word(" see", 0.1, 0.2, 1)])
        out = routing.estimate(h, 1, f, p)
        assert all(0 < y < 1 for y in [*out["word_error"], out["any_error"]])
        assert labels("I sea", h) == [0, 1]
        assert labels("now I see", h) == [0, 0]
        assert labels("see", h) == [1, 0]
    rows = [{"tiny": {"labels": [0, 1], "p": [0.1, 0.6], "we": 2, "segment": 0.9}}]
    stats = reliability(rows, "tiny", "word")
    assert stats["precision"] == stats["recall"] == 1
    assert stats["ece"] == pytest.approx(0.25)
    assert reliability(rows, "tiny", "segment")["ece"] == pytest.approx(0.1)
    with pytest.raises(ValueError, match="locked"):
        train([{"part": "test"}], [])
    with pytest.raises(ValueError, match="leakage"):
        train([{"part": "fit", "speaker": "a"}], [{"part": "cal", "speaker": "a"}])


@pytest.mark.parametrize(
    "bad",
    [
        {"model": "turbo"},
        {"device": "cuda"},
        {"language": "de"},
        {"precision": "float16"},
        {"effort": 1.1},
        {"reserve": -1},
        {"review_seconds": float("nan")},
        {"glossary": [" "]},
    ],
)
def test_reject_unprofiled(bad):
    with pytest.raises(ValueError):
        Settings(mode="adaptive", **bad)


def test_terms_and_timing():
    words = [
        {"text": " eigen", "start": 0, "end": 0, "flags": [], "confidence": 0.8},
        {"text": " value.", "start": 2, "end": 3, "flags": [], "confidence": 0.9},
    ]
    tags = review.terminology(words, ["eigenvalue | eigen value"])
    assert tags[0]["alias"] and tags[0]["term"] == "eigenvalue"
    assert tags[0]["observed"] == "eigen value."
    review.anomalies(words, np.full(audio.RATE * 4, 1000, dtype="<i2"))
    assert "check timing" in words[0]["flags"]
    assert "check preceding gap" in words[1]["flags"]
    assert "glossary" in words[0]["flags"]
    cues = engine.cues(words, False)
    assert review.queue(words, cues, 0) == []
    assert sum(e["seconds"] for e in review.queue(words, cues, 1)) <= 1


def test_adaptive_resume_and_empty(monkeypatch, tmp_path):
    calls = []

    def decode(name, s, x, beam):
        calls.append(name)
        if len(calls) == 2:
            raise Cancelled()
        return Hypothesis(name, [Word(" check", 0.6, 0.9, 0.3)])

    monkeypatch.setattr(models, "decode", decode)
    monkeypatch.setattr(audio, "windows", lambda *_: [(0, 80000), (80000, 160000)])
    raw = np.zeros(160000, dtype="<i2")
    s = Settings(mode="adaptive")
    with pytest.raises(Cancelled):
        engine.process(raw, s, tmp_path)
    assert (tmp_path / "decode-0-parakeet.json").exists()
    doc = engine.process(raw, s, tmp_path)
    assert doc["allocation"]["decoder_cpu_seconds"] >= 0
    assert len(calls) == 3
    assert doc == engine.process(raw, s, tmp_path)
    assert doc["allocation"]["predicted_cpu"] <= doc["allocation"]["estimated_ceiling"]
    assert len(doc["words"]) == 2 and all("error_probability" in w for w in doc["words"])
    assert doc["audit"][0]["risk"]["expected_edits"] >= 0
    assert doc["review"][0]["calibrated"]
    with pytest.raises(ValueError, match="policy changed"):
        engine.process(raw, Settings(mode="adaptive", effort=0.1), tmp_path)
    monkeypatch.setattr(audio, "windows", lambda *_: [])
    empty = engine.process(raw, s, tmp_path / "silence")
    assert empty["allocation"]["retries"] == 0 and empty["review"] == []


def test_retry_keep_expert(tmp_path):
    from dataclasses import asdict

    for name, seq, conf in (
        ("parakeet", "hello audio world play", 0.01),
        ("tiny", "good loud audio world win", 0.99),
    ):
        h = Hypothesis(name, [Word(" " + w, i, i + 0.5, conf) for i, w in enumerate(seq.split())])
        engine.save(
            tmp_path / f"decode-0-{name}.json",
            {"candidate": asdict(h), "risk": {"word_error": [0.2] * len(h.words)}},
        )
    _, selected, ds, risk = adaptive.chosen(
        tmp_path, 0, {"initial": "tiny", "final": "parakeet"}, (0, 160000, 0, 160000)
    )
    assert [w.text for w in selected] == [" hello", " audio", " world", " play"]
    assert len(risk["word_error"]) == 4
    assert [(d["offset"], d["length"], d["selected"]) for d in ds] == [(0, 1, 0), (3, 1, 0)]


def test_api_adapter_and_cleanup(tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))

    class Custom:
        def decode(self, x, language, beam, terms):
            assert x.dtype == np.float32
            return Hypothesis("lab", [Word(f" answer{beam}", 0.1, 0.2, 0.96)], language)

    s = Settings(mode="offline", model="custom.lab")
    events = []
    result = transcribe(
        SAMPLE,
        s,
        adapters={"custom.lab": Custom()},
        reconcile=lambda hyps, terms: (hyps[-1].words, []),
        progress=lambda *a: events.append(a),
    )
    assert events[-1][0] == 1
    assert "answer1" in export(result, "txt")
    assert json.loads(export(result, "json"))["schema_version"] == "1.1"
    with pytest.raises(Cancelled):
        transcribe(SAMPLE, s, adapters={"custom.lab": Custom()}, cancelled=lambda: True)
    with pytest.raises(ValueError, match="local only"):
        transcribe(SAMPLE, Settings(mode="hybrid", consent=True, budget=1))
    with pytest.raises(ValueError, match="adapter"):
        transcribe(SAMPLE, s)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("data", ["[]", "oops", '{"mode":"hybrid","consent":true,"budget":1}'])
def test_cli_reject_config(tmp_path, monkeypatch, data):
    cfg = tmp_path / "bad.json"
    cfg.write_text(data)
    monkeypatch.setattr(sys, "argv", ["syllabraid", "transcribe", "ab.wav", "--config", str(cfg)])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 2


@pytest.mark.skipif(not os.getenv("SYLLABRAID_REAL"), reason="Uses installed local models")
@pytest.mark.parametrize("effort", [0, 1])
def test_real_adaptive(effort):
    s = Settings(mode="adaptive", effort=effort, threads=1, glossary=["gospel"])
    doc = transcribe(SAMPLE, s)
    assert doc["words"] and doc["review"]
    assert doc["audit"][0]["routing"]["final"] == ("tiny" if effort == 0 else "parakeet")
    assert all(0 <= w["error_probability"] <= 1 for w in doc["words"])


def test_recheck_budget_and_recovery(monkeypatch, tmp_path):
    monkeypatch.setattr(audio, "windows", lambda *_: [(i * 80000, (i + 1) * 80000) for i in range(4)])
    monkeypatch.setattr(routing, "quote", lambda seconds, *_: routing.Quote(seconds, 1, 2, 1))
    calls = []

    def decoder(name, *_):
        calls.append(name)
        return Hypothesis(name, [Word(" missed" if name == "tiny" else " mist", 1, 1.5, 0.5)])

    def estimate(h, *_):
        return {
            "any_error": 0.65,
            "recoverable": 1 if h.source == "tiny" else 0,
            "word_error": [0.3],
            "expected_edits": 0.7,
        }

    monkeypatch.setattr(models, "decode", decoder)
    monkeypatch.setattr(routing, "estimate", estimate)
    raw = np.zeros(320000, dtype="<i2")
    options = Settings(mode="adaptive", effort=0.5, reserve=1)
    result = engine.process(raw, options, tmp_path)
    assert calls == ["tiny"] * 4 + ["parakeet"]
    first = result["audit"][0]
    assert first["routing"]["initial"] == "tiny" and first["routing"]["final"] == "parakeet"
    assert result["words"][0]["text"] == " mist"
    assert {"estimated error risk", "disputed"} <= set(result["words"][0]["flags"])
    assert first["decisions"][0]["options"] == ["mist", "missed"]
    assert result["allocation"]["predicted_cpu"] == result["allocation"]["estimated_ceiling"] == 6
    assert result["allocation"]["retries"] == 1
    assert engine.process(raw, options, tmp_path) == result
    assert len(calls) == 5


def test_review_warnings_do_not_outweigh_fitted_risk():
    words = [
        {"confidence": 0.98, "error_probability": 0.01, "flags": ["glossary", "check timing"]},
        {"confidence": 0.99, "error_probability": 0.85, "flags": []},
    ]
    segs = [{"first": i, "last": i, "start": i, "end": i + 1} for i in range(2)]
    assert review.queue(words, segs, 1)[0]["index"] == 1
    assert review.queue(words, segs, 1, warning_bonus=True)[0]["index"] == 0


@pytest.mark.parametrize(
    ("language", "runtime", "fitted"),
    [
        ("en", "cpu/int8", True),
        ("fr", "cpu/int8", False),
        ("en", "cuda/float16", False),
        (None, "cpu/int8", False),
    ],
)
def test_fast_risk_scope(tmp_path, monkeypatch, language, runtime, fitted):
    monkeypatch.setattr(audio, "windows", lambda *_: [(0, 16000), (16000, 32000)])
    monkeypatch.setattr(
        models,
        "decode",
        lambda *_: Hypothesis(
            "tiny/1", [Word(" do", 0.1, 0.25, 0.8), Word(" well", 0.75, 0.85, 0.97)], language, runtime
        ),
    )
    out = engine.process(
        np.zeros(32000, dtype="<i2"), Settings(mode="fast", model="tiny", language=language), tmp_path
    )
    assert len(out["words"]) == 3
    assert all(("error_probability" in w) == fitted for w in out["words"])
    assert all(("risk" in a) == fitted for a in out["audit"])
    assert out["allocation"] is None


@pytest.mark.skipif(not os.getenv("SYLLABRAID_REAL"), reason="Uses installed local models")
@pytest.mark.parametrize("name", ["tiny", "parakeet"])
def test_fast_fitted_review(name):
    result = transcribe(
        SAMPLE, Settings(mode="fast", model=name, language="en", device="cpu", threads=1)
    )
    assert result["review"] and all(q["calibrated"] for q in result["review"])
    assert all(len(a["candidates"]) == 1 for a in result["audit"])
