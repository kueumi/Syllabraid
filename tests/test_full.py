import json
import wave

import pytest

from benchmarks.full.capture import digest
from benchmarks.full.report import LABELS, MODELS, build
from benchmarks.full.schedule import replay
from benchmarks.full.study import evaluate, transcript


def test_untimed_and_caption(tmp_path):
    nlp = tmp_path / "test.nlp"
    nlp.write_text("token|ts\ncheck|1.2\nmissing|\nprofit|3\n")

    def read(path):
        return transcript(tmp_path, {"file": path.name, "sha256": digest(path)})

    a, info = read(nlp)
    assert a == ["check", "missing", "profit"]
    assert info["untimed"] == 1 and info["tech_words"] == 1
    vtt = tmp_path / "test.vtt"
    vtt.write_text("WEBVTT\n\n00:00:01.200 --> 00:00:03.000\nPROFESSOR: check <i>missing</i> profit\n")
    b, meta = read(vtt)
    assert a == b and meta["first"] == 1.2 and meta["last"] == 3
    with pytest.raises(ValueError, match="digest"):
        transcript(tmp_path, {"file": nlp.name, "sha256": "invalid"})


def test_full_replay(tmp_path):
    with wave.open(str(tmp_path / "unit.wav"), "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        f.writeframes(bytes(120 * 32000))
    words = [
        {"start": i + 0.2, "end": i + 0.65, "text": "fictional", "confidence": 0.95 if i % 3 else 0.4}
        for i in range(100)
    ]
    (tmp_path / "unit.json").write_text('{"sha":"sample"}')
    (tmp_path / "unit-tiny.json").write_text(
        json.dumps(
            {"sha": "sample", "duration": 120, "words": words, "cpu": 0, "wall_sum": 0, "peak": 0}
        )
    )
    replay(tmp_path, "unit", "tiny")
    ref = ["fictional"] * 100
    ref[50] = "revenue"
    ref.insert(90, "variable")
    r = evaluate(
        tmp_path,
        "unit",
        "tiny",
        ref,
        {"ref": 101, "untimed": 1, "first": 1, "last": 119, "tech_words": 1},
    )
    assert "fictional" not in json.dumps(r)
    assert r["total"]["found"] == 2 and r["total"]["tech"] == 1
    assert {p: len(items) for p, items in r["results"].items()} == {
        "1": 4,
        "2": 4,
        "5": 12,
        "10": 4,
        "20": 4,
    }
    for k in ["switch", "truncated"]:
        d = r["results"]["5"][k]
        assert d["ticks"] + 20 * d["clips"] <= 60
    rows = [dict(r, id=i, sha=i, model=m) for i in LABELS for m in MODELS]
    assert "Leave-one-recording" in build(rows)
    with pytest.raises(ValueError, match="one decode"):
        build(rows[1:])
    rows[0]["sha"] = "different"
    with pytest.raises(ValueError, match="Unpaired"):
        build(rows)
