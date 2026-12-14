"""Compatibility and safety checks, not a multilingual accuracy study."""

import json

import numpy as np
import pytest

from syllabraid import Hypothesis, Settings, Word, engine, export
from syllabraid.config import languages_for
from syllabraid.exports import FORMATS
from syllabraid_proof import analyze, inspect_text, parse, plan

EXAMPLES = {
    "en": "Check the résumé.",
    "es": "¿Dónde está el niño?",
    "fr": "L’été à Lyon.",
    "de": "Um fünf Uhr in Köln.",
    "zh": "请检查矩阵A的特征值。",
    "ja": "行列Aの固有値です。",
    "ko": "행렬의 고윳값입니다.",
    "ar": "راجِعْ هذه الجملة.",
}


@pytest.mark.parametrize("code,text", EXAMPLES.items())
def test_proof_and_unicode_exports(code, text):
    source = f"WEBVTT\n\n00:00.000 --> 00:04.000\n{text}"
    report = analyze(source, language=code)
    assert report["quality"]["scoring"] == "heuristic"
    assert all(w["approximate"] for w in report["words"])
    if code in ("ja", "zh"):
        assert len(report["words"]) > 5
    review = plan(report, 4, method="exact")
    assert review["queue"][0]["text"] == text
    assert review["charged_seconds"] <= 4
    doc = {
        "settings": {"clean": False},
        "segments": [{"start": 0, "end": 4, "text": text, "speaker": None}],
    }
    for fmt in FORMATS:
        assert text in export(doc, fmt).encode("utf-8").decode("utf-8")


def test_words_and_graphemes():
    data = [{"word": "東京", "start": 0, "end": 1}, {"word": "大学", "start": 1, "end": 2}]
    assert len(parse(data)) == 2
    assert plan(analyze(data), 2)["queue"][0]["text"] == "東京大学"
    text = "か\u3099く AI技術。"
    words = parse({"segments": [{"text": text, "start": 0, "end": 3}]})
    assert [w["text"] for w in words] == ["か\u3099", "く", "AI", "技", "術。"]
    assert plan(analyze(words), 3)["queue"][0]["text"] == text
    assert inspect_text("测量方差。", glossary=["公差 | 方差"])["prompts"][0]["column"] == 3


def test_safe_unknown_and_conflicts():
    raw = [{"word": "test", "probability": 0.7, "start": 0, "end": 1}]
    for label in [None, "und", "fr", "de", "zh", "es", "ja", "ko", "ar"]:
        assert analyze(raw, language=label)["words"][0]["emitted"] is None
    english = analyze(raw, language="en")
    assert english["quality"]["estimated_words"] == 1
    assert analyze(raw, language="en", estimate=False)["words"][0]["emitted"] is None
    for source in (
        {"language": "de", "words": raw},
        {"audit": [{"language": "en"}, {"language": "fr"}], "words": raw},
    ):
        assert analyze(json.dumps(source), language="en")["words"][0]["emitted"] is None


def test_capabilities():
    assert len(languages_for("parakeet")) == 25
    assert len(languages_for("base")) == 99
    assert len(languages_for("turbo")) == 100
    assert Settings(language="zh-CN").language == Settings(language="cmn").language == "zh"
    assert Settings(language="auto").language is None
    assert Settings(model="turbo", language="yue").language == "yue"
    for args in [
        {"language": "yue"},
        {"language": "xx"},
        {"language": "fr", "mode": "adaptive"},
        {"model": "turbo", "second": "tiny", "language": "yue"},
    ]:
        with pytest.raises(ValueError):
            Settings(**args)


def test_auto_crosscheck_and_cleanup(monkeypatch, tmp_path):
    def first(name, *_):
        assert name == "turbo"
        return Hypothesis("turbo/5", [Word(" Um fünf Uhr", 0, 0.9, 0.8)], "de")

    monkeypatch.setattr(engine.models, "decode", first)
    monkeypatch.setattr(engine.audio, "windows", lambda *args: [(0, 16000)])
    settings = Settings(mode="offline", model="turbo", second="base.en", clean=True)
    doc = engine.process(
        np.zeros(16000, dtype="<i2"), settings, tmp_path, lambda *args: None, lambda: None
    )
    assert doc["segments"][0]["text"] == "Um fünf Uhr"
    assert doc["cleanup_requested"] and not doc["settings"]["clean"]
    assert doc["audit"][0]["language_source"] == "detected"
