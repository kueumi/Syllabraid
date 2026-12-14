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


def test_published_panel_matches_source_and_recall():
    from pathlib import Path

    from benchmarks.full.capture import MANIFEST
    from benchmarks.full.report import paired
    from benchmarks.full.study import OUT
    from benchmarks.proof.prepare import SOURCES

    inputs = json.loads(MANIFEST.read_bytes())
    hashes = {f["sha256"] for s in inputs.values() for f in s.values()}
    assert len(hashes) == 8
    assert hashes.isdisjoint(f["sha256"] for f in json.loads(SOURCES.read_bytes()).values())
    rows = [json.loads(line) for line in (OUT / "records.jsonl").read_text().splitlines()]
    assert len(paired(rows)) == 4
    assert build(rows) == Path("docs/TABLES-04.md").read_text(encoding="utf8")
    checks = json.loads((OUT / "concentration.json").read_bytes())
    for r, x in zip(rows, checks, strict=True):
        assert (r["id"], r["model"]) == (x["id"], x["model"])
        total = r["total"]
        assert total["found"] == total["delete"] + total["ins"] + total["sub"]
        for pct, choices in r["results"].items():
            assert len(choices) == (12 if pct == "5" else 4)
            for key, d in choices.items():
                assert 0 <= d["found"] <= total["found"]
                assert d["ticks"] + d["clips"] * d["switch"] <= r["seconds"] * int(pct) / 10
                if pct == "5" and key in x:
                    assert x[key]["anchors_with_an_edit"] == d["hits"]
                    assert x[key]["deletions"] == d["delete"]
        assert r["results"]["5"]["exact"]["method"] == "exact"
        for name in ("text", "wave"):
            for bins in r["calibration"][name].values():
                assert sum(b[0] for b in bins) == total["n"]
