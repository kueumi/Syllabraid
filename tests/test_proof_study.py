from __future__ import annotations

import random
import wave

import pytest
from rapidfuzz.distance import Levenshtein

from benchmarks.proof.labels import labels
from benchmarks.proof.study import evaluate, prefix
from syllabraid_proof import Word, parse


def test_prefix_matches_full_sweep():
    rng = random.Random(281)
    for _ in range(120):
        r, a, b = [rng.choices("abc", k=rng.randint(1, 80)) for _ in range(3)]

        def cost(k, r=r, a=a, b=b):
            return sum(Levenshtein.distance(r[:k], h) for h in (a, b))

        assert cost(len(prefix(r, [a, b]))) == min(cost(i) for i in range(len(r) + 1))


def test_deletion_anchor():
    y = labels(
        ["a", "b", "c", "d", "e", "f", "g"],
        parse([Word("a", 0, 1), Word("d", 1, 2), Word("f", 3, 4)]),
        5,
    )
    assert [r["delete"] for r in y] == [0, 2, 2]


def test_full_scoring_without_panel(tmp_path):
    p = tmp_path / "a.wav"
    with wave.open(str(p), "wb") as f:
        f.setparams((1, 2, 8000, 0, "NONE", ""))
        f.writeframes(bytes(2 * 8000 * 60))
    w = [
        {"text": str(i), "start": i, "end": i + 0.5, "confidence": 0.8, "flags": []} for i in range(60)
    ]
    src = {
        "words": w,
        "segments": [{"first": i, "last": i + 3, "start": i, "end": i + 3.5} for i in range(0, 60, 4)],
        "elapsed": 0,
        "cpu": 0,
    }
    row = evaluate(
        {"id": "fixture", "seconds": 60}, "test", [str(i) for i in range(60) if i % 3], src, w, p
    )
    assert row["total"]["ins"] == 20
    for data in row["budgets"].values():
        assert data["oracle"]["found"] >= data["proposed"]["found"]


def test_pilot_score_and_guard(tmp_path):
    from benchmarks.proof.boundaries import guarded
    from benchmarks.proof.trial import score

    (tmp_path / "A-reference.txt").write_text("a b c")
    (tmp_path / "A-ordinary.json").write_text('[{"text":"a"},{"text":"wrong"},{"text":"c"}]')
    (tmp_path / "saved.txt").write_text("a b c")
    result = score(tmp_path, "A", tmp_path / "saved.txt")
    assert result["net_edits_removed"] == 1
    draft = [{"text": t, "start": k} for k, t in enumerate(["a", "wrong", "c"])]
    rival = [{"text": t, "start": k} for k, t in enumerate(["a", "b", "c"])]
    q = {"indices": [1], "start": 0.5, "end": 2}
    assert guarded(draft, rival, q) == (1, 2, [rival[1]])
    assert guarded(draft, [], q) is None
    assert guarded(draft, rival[:2], q) is None


def test_contiguous_reference_restores_missing_times(tmp_path):
    from benchmarks.proof.repair import contiguous

    p = tmp_path / "call.nlp"
    p.write_text("token|ts\nfirst|\nsecond|100\nthird|\nfourth|300\nfifth|\n")
    assert contiguous(p) == ("first second third", 2)


def test_trial_integrity_and_report():
    from benchmarks.proof.repair import records
    from benchmarks.proof.report import BUDGETS, DEFAULT, summarize

    original, revised = records(DEFAULT)
    assert len(original) == len(revised) == 100
    assert len({r["cluster"] for r in original}) == 37
    assert len({r["audio_sha256"] for r in original}) == 50
    assert sum(r.get("restored", 0) for r in revised) == 1308
    for rows in (original, revised):
        for r in rows:
            for pct in BUDGETS:
                metrics = r["budgets"][pct]
                for name, m in metrics.items():
                    assert m["ticks"] <= int(pct) * r["seconds"] / 10 + 1e-4
                    if name != "original":
                        assert m["found"] <= metrics["oracle"]["found"]
                    assert m["found"] == pytest.approx(m["ins"] + m["sub"] + m["delete"])
    m = summarize(original, "5")
    assert round(m["v02"]["delta"], 2) == 4.71
    assert m["original"]["delta_ci"][0] < 0 < m["original"]["delta_ci"][1]
