"""Synthetic invariant checks. No observations or participant data."""

import pytest

from study.pilot import ACTIVITY, ORDER, SURVEY, order, summary


def fixture(code, n, period):
    stimulus, condition = ORDER[n][period - 1]
    return {
        "code": str(code),
        "sequence": n,
        "period": period,
        "stimulus": stimulus,
        "condition": condition,
        "elapsed_seconds": 6,
        "pause_seconds": 0,
        "finished": 1,
        "timeout": 0,
        "reference_words": 10,
        "initial_edits": 2,
        "final_edits": int(condition == "ordinary"),
        "meaning_errors": "",
        "clip_starts": 1,
        "replays": 0,
        "protocol_deviation": "",
        **dict.fromkeys(ACTIVITY, 1),
        **dict.fromkeys(SURVEY, ""),
    }


def test_pairing_and_missingness():
    seq = order(2)
    assert sorted(seq[:4]) == sorted(seq[4:]) == list(ORDER)
    items = [fixture(code, n, k) for code, n in enumerate(seq) for k in (1, 2)]
    result = summary(items)
    assert result["complete_pairs"] == 8
    assert result["within_assisted_minus_ordinary"]["final_wer"]["interval"] == pytest.approx(
        [-0.1, -0.1]
    )
    assert result["groups"]["condition"]["ordinary"]["usability_1_7"]["missing"] == 8
    assert summary(items[:3])["complete_pairs"] == 1
    with pytest.raises(ValueError):
        summary(items + items[:1])
    with pytest.raises(ValueError):
        summary([dict(items[0], elapsed_seconds=360)])
    with pytest.raises(ValueError, match="No observations"):
        summary([])
