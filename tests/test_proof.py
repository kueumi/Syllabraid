from __future__ import annotations

import json
import random
import wave
from itertools import combinations

import pytest

from syllabraid_proof import Word, advance, analyze, load, parse, plan, replan
from syllabraid_proof.intervals import covered, fill, optimize, union


def test_exact_matches_exhaustive_search():
    rng = random.Random(91)
    for _ in range(300):
        n = rng.randint(1, 9)
        spans = []
        a = b = 0
        for _ in range(n):
            a += rng.randrange(5)
            b = max(a + rng.randint(1, 6), b)
            spans.append((a, b))
        cap = rng.randint(0, 16)
        values = [rng.randint(0, 8) for _ in spans]

        def cost(blocks):
            return sum(y - x for x, y in blocks)

        blocks, _ = optimize(spans, values, cap, method="exact")
        assert cost(blocks) <= cap
        assert cost(fill(spans, rng.sample(range(n), n), cap)) <= cap
        assert sum(values[i] for i in covered(spans, blocks)) == max(
            sum(values[i] for i in s)
            for k in range(n + 1)
            for s in combinations(range(n), k)
            if cost(union(spans, s)) <= cap
        )


def test_shared_context_beats_greedy_and_large_fallback():
    spans = [(0, 10), (3, 13), (18, 28)]
    scores = [5, 5, 6]
    assert optimize(spans, scores, 13) == ([(0, 13)], "exact")
    assert optimize(spans, scores, 13, max_cells=1) == ([(18, 28)], "greedy")
    with pytest.raises(ValueError):
        optimize(spans, scores, 13, max_cells=1, method="exact")
    with pytest.raises(ValueError):
        optimize([(1, 5), (2, 4)], [1, 1], 10)


@pytest.mark.parametrize(
    "source",
    [
        [Word("test", 0, 1, 0.4)],
        {"words": [{"word": "test", "start": 0, "end": 1, "probability": 0.4}]},
        {"segments": [{"words": [{"text": "test", "start": 0, "end": 1, "confidence": 0.4}]}]},
        {"chunks": [{"text": "test", "timestamp": [0, 1], "score": 0.4}]},
        {"result": [{"word": "test", "start": 0, "end": 1, "conf": 0.4}]},
        {
            "results": [
                {
                    "alternatives": [
                        {
                            "words": [
                                {
                                    "word": "test",
                                    "startTime": "0s",
                                    "endTime": {"seconds": 1},
                                    "confidence": 0.4,
                                }
                            ]
                        }
                    ]
                }
            ]
        },
        {
            "results": {
                "channels": [
                    {
                        "alternatives": [
                            {"words": [{"word": "test", "start": 0, "end": 1, "confidence": 0.4}]}
                        ]
                    }
                ]
            }
        },
        "start,end,word,confidence\n0,1,test,0.4",
    ],
)
def test_formats(source):
    w = analyze(source, language="en")["words"][0]
    assert w["confidence"] == 0.4 and w["text"] == "test"
    assert w["emitted"] == pytest.approx(w["substitution"] + w["insertion"])
    assert 0 < w["emitted"] < 1 and 0 < w["deletion"] < 1


@pytest.mark.parametrize(
    "source",
    [
        [Word("ok", 1, 0.1)],
        [Word("ok", 0, 1, 2)],
        [Word("ok", 0, float("nan"))],
        [Word("one", 1, 2), Word("two", 0, 3)],
        [Word("a", 0, 2), Word("b", 1, 1.5)],
        [42],
        "WEBVTT\n\n",
        '{"a":1}',
    ],
)
def test_invalid(source):
    with pytest.raises(ValueError):
        parse(source)


def test_approximate_has_no_fake_probabilities(tmp_path):
    s = "1\n00:00:00,000 --> 00:00:02,000\nFirst <b>phrase</b>.\n"
    path = tmp_path / "test.srt"
    path.write_text(s)
    assert load(path) == parse("WEBVTT\n\n" + s.replace(",", "."))
    doc = analyze(s)
    assert doc["quality"]["expected_errors"] is None
    assert doc["words"][1]["start"] == 1
    assert plan(doc, 2)["illustrative_work_seconds"] is None
    assert plan(doc, 0)["queue"] == []


def test_state_and_evidence(tmp_path):
    wav = tmp_path / "file.wav"
    with wave.open(str(wav), "wb") as f:
        f.setparams((1, 2, 8000, 0, "NONE", ""))
        f.writeframes(bytes(8000 * 2 * 12))
    words = [Word("fizz", i, i + 0.5, 0.2) for i in (1, 4, 7, 10)]
    doc = analyze(words, audio=wav, alternative=[Word("physics", 1, 1.5)], glossary=["FIS | fizz"])
    assert doc["words"][0]["text"] == "fizz"
    assert {x["text"] for x in doc["words"][0]["suggestions"]} == {"FIS", "physics"}
    first = plan(doc, 3, importance=1)["queue"][0]
    state = advance(doc, {}, first, corrected=first["focus"])
    nxt = replan(doc, 3, state)
    assert nxt["queue"] and nxt["listening_seconds"] + state["spent"] <= 3
    assert "Previously corrected term" in nxt["queue"][0]["reasons"]
    assert set(nxt["queue"][0]["indices"]).isdisjoint(first["indices"])
    assert advance(doc, state, nxt["queue"][0], skip=True)["skipped"] == 1
    with pytest.raises(ValueError):
        advance(doc, {}, first, corrected=99)
    json.dumps([doc, nxt, state], allow_nan=False)


def test_long_documents_and_empty():
    assert plan(analyze([]), 0)["queue"] == []
    r = analyze([Word("Go", i / 2, i / 2 + 0.5) for i in range(7200)])
    p = plan(r, 180)
    assert p["method"] == "greedy" and 178 <= p["listening_seconds"] <= 180
    for t in (-1, float("nan")):
        with pytest.raises(ValueError):
            plan(r, t)
