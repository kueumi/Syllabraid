import json
import sys

import pytest

from syllabraid_proof import Word, analyze, inspect_text, load, parse
from syllabraid_proof.__main__ import main


def test_mixed_whisper_jsonl(tmp_path):
    segments = [
        {
            "start": 0,
            "end": 1,
            "text": " a",
            "words": [{"word": " a", "start": 0, "end": 1, "probability": 0.62}],
        },
        {"start": 1, "end": 2, "text": "cue"},
    ]
    path = tmp_path / "speech.jsonl"
    path.write_text("\n".join(json.dumps(s) for s in segments), encoding="utf-8-sig")
    assert load(path) == parse({"segments": segments, "text": " a cue"})
    assert analyze(load(path), language="en")["quality"]["estimated_words"] == 1
    assert parse([segments[0], Word("b", 1, 2)])[1]["text"] == "b"


def test_cpp_and_time_fields():
    report = analyze(
        {
            "transcription": [
                {"text": "Hello world", "offsets": {"from": 20, "to": 2020}, "tokens": [{"p": 0.8}]}
            ]
        }
    )
    assert report["words"][1]["start"] == 1.02
    assert report["words"][1]["confidence"] is None
    assert report["quality"]["approximate_times"] == 2
    assert parse({"start_time": "0.5s", "end_time": "1.5s", "word": "x"}) == parse(
        [{"timestamp": [0.5, 1.5], "word": "x"}]
    )
    with pytest.raises(ValueError, match="times|time"):
        parse([{"word": "x", "start": "bad", "end": 1}])
    with pytest.raises(ValueError, match="confidence"):
        parse([{"word": "x", "start": 0, "end": 1, "confidence": True}])


def test_untimed():
    text = (
        "This is a a test.\n∑  Eye gen value [inaudible]\nAlpha beta alpha beta.\nLast line\nLast line"
    )
    result = inspect_text(text, glossary="eigenvalue | eye gen value")
    assert result["mode"] == "untimed" and not result["truncated"]
    assert len(result["prompts"]) == 5
    for item in result["prompts"]:
        line = text.splitlines()[item["line"] - 1]
        assert line[item["column"] - 1 : item["end_column"] - 1] == item["text"]
        assert "start" not in item and "confidence" not in item
    assert [p["suggestion"] for p in result["prompts"] if p["suggestion"]] == ["eigenvalue"]
    assert inspect_text(text, limit=1)["truncated"]
    with pytest.raises(ValueError):
        inspect_text(" ")


def test_cli(tmp_path, monkeypatch, capsys):
    def cli(*argv):
        monkeypatch.setattr(sys, "argv", ["syllabraid-proof", *map(str, argv)])
        main()
        return capsys.readouterr().out

    assert "eigenvalue" in cli("--demo")
    assert json.loads(cli("--demo", "--json", "--switch-seconds", 1))["plan"]["charged_seconds"] <= 4
    path = tmp_path / "review.txt"
    path.write_text("see see", encoding="utf8")
    assert json.loads(cli(path))["prompts"][0]["line"] == 1
    assert "Line 1" in cli(path, "--summary")
    with pytest.raises(SystemExit):
        cli(path, "--seconds", 3)
    with pytest.raises(SystemExit):
        cli("--demo", "--output", path)
    assert path.read_text() == "see see"
