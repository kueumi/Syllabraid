import pytest

from benchmarks.metrics import diarization, errors, normalize, timing
from benchmarks.report import compare


def test_rates():
    assert normalize("DON’T,  stop!") == "dont stop"
    assert errors("one two", "one")["we"] == 1
    assert errors("a b", "a b")["ce"] == 0
    assert errors("", "mistake")["we"] == 1


def test_der():
    a = [{"start": 0, "end": 2, "speaker": "A"}, {"start": 2, "end": 3, "speaker": "B"}]
    b = [{"start": 0, "end": 2, "speaker": "Bob"}, {"start": 2, "end": 3, "speaker": "Alice"}]
    assert diarization(a, b)["diarization_error"] == 0
    assert diarization(a, b[:1])["diarization_error"] == 1
    assert diarization(a, [])["diarization_error"] == 3


def test_timing():
    assert (
        timing([{"text": "a", "start": 1, "end": 2}], [{"text": "a", "start": 0, "end": 3}])[
            "timestamp_abs"
        ]
        == 2
    )


def test_paired():
    row = {
        "speaker": "X",
        "id": 1,
        "split": "test",
        "nw": 10,
        "we": 2,
        "snr": None,
        "duration": 10,
        "time": 1,
    }
    with pytest.raises(ValueError):
        compare([row], [dict(row, id=2)])
    assert compare([row], [dict(row, we=1)])["ci95_pp"] == [10, 10]
