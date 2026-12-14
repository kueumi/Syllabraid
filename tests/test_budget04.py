"""Check against an independent enumeration of feasible audio masks, including extra gap playback."""

from __future__ import annotations

import itertools
import random

import pytest

from syllabraid_proof import Word, advance, analyze, plan, replan
from syllabraid_proof.intervals import schedule


def masks(width):
    for bits in range(1 << width):
        # Each run of adjacent ones is a distinct playback interval.
        yield bits, bits.bit_count(), (bits & ~(bits << 1)).bit_count()


def bitmap(a, b):
    return ((1 << (b - a)) - 1) << a


def test_all_small_monotone_families():
    # Unlike an all-subsets oracle, this permits arbitrary intervening audio.
    width = 4
    choices = list(masks(width))
    intervals = list(itertools.combinations(range(width + 1), 2))
    for spans in itertools.combinations_with_replacement(intervals, 3):
        if not spans[0][1] <= spans[1][1] <= spans[2][1]:
            continue
        for scores in [(1, 2, 3), (2, 0, 2), (3, 1, 1)]:
            for switch in [0, 1, 2]:
                for cap in range(width + switch + 1):
                    check(spans, scores, switch, cap, choices)


def check(spans, scores, switch, cap, choices):
    def score(mask):
        return sum(
            v for span, v in zip(spans, scores, strict=True) if mask & bitmap(*span) == bitmap(*span)
        )

    blocks, _ = schedule(spans, scores, cap, switch=switch, method="exact")
    actual = sum(bitmap(a, b) for a, b in blocks)
    assert sum(b - a + switch for a, b in blocks) <= cap
    assert score(actual) == max(score(m) for m, n, r in choices if n + switch * r <= cap)


def test_larger_masks_and_greedy():
    rng = random.Random(4104)
    choices = list(masks(10))
    for _ in range(200):
        a = b = 0
        spans = []
        for _ in range(rng.randrange(1, 13)):
            a = rng.randint(a, 9)
            b = max(b, rng.randint(a + 1, 10))
            spans.append((a, b))
        scores = [rng.randint(0, 7) for _ in spans]
        switch, cap = rng.randint(0, 5), rng.randint(0, 16)
        check(spans, scores, switch, cap, choices)
        blocks, _ = schedule(spans, scores, cap, switch=switch, method="greedy")
        assert sum(b - a + switch for a, b in blocks) <= cap


def test_switch_is_charged_once_and_never_played():
    d = analyze([Word("a", 0, 1, 0.6), Word("b", 1.5, 2, 0.5), Word("c", 5, 6, 0.3)])
    q = plan(d, 5, context=0, switch_seconds=0.99)
    assert q["charged_seconds"] == 5
    assert q["listening_seconds"] == 3
    assert sorted((r["start"], r["end"]) for r in q["queue"]) == [(0, 2), (5, 6)]
    state = advance(d, {}, q["queue"][0])
    assert state["spent"] == q["queue"][0]["seconds"] + 1
    nxt = replan(d, 5, state, context=0, switch_seconds=1)
    assert nxt["charged_seconds"] + state["spent"] == 5
    assert plan(d, 1.99, context=0, switch_seconds=1.05)["charged_seconds"] == 1.6
    with pytest.raises(ValueError):
        plan(d, 2, switch_seconds=-1)
