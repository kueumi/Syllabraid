import json

import numpy as np
import pytest

from syllabraid import audio, cloud, engine, models
from syllabraid.config import Hypothesis, Settings, Word


def run(monkeypatch, tmp_path, budget=0.5, mode="hybrid", bad=False):
    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    monkeypatch.setenv("SYLLABRAID_ENABLE_CLOUD", "1")
    monkeypatch.setattr(audio, "windows", lambda x, c: [(0, len(x))])
    monkeypatch.setattr(
        models,
        "decode",
        lambda n, s, x, b, *a: Hypothesis(str(b), [Word(" a" if b == 5 else " b", 1, 2, 0.11)]),
    )
    calls = []

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            v = {"votes": [{"id": 99 if bad else 0, "choice": "B", "confidence": 0.91}]}
            return {
                "status": "completed",
                "usage": {"input_tokens": 1000, "output_tokens": 80},
                "output": [
                    {"type": "message", "content": [{"type": "output_text", "text": json.dumps(v)}]}
                ],
            }

    def mock(url, **kwargs):
        calls.append(kwargs["json"])
        return Response()

    monkeypatch.setattr(cloud.httpx, "post", mock)
    result = engine.process(
        np.zeros(160000, dtype="<i2"),
        Settings(mode=mode, consent=mode == "hybrid", budget=budget, terms="Syllabraid"),
        tmp_path,
    )
    assert "mock-only" not in json.dumps(result)
    return calls, result


def test_disputed_clip_only(monkeypatch, tmp_path):
    calls, doc = run(monkeypatch, tmp_path)
    (request,) = calls
    assert request["model"] == "gpt-6.3-astra" and request["store"] is False
    clip, text = request["input"][0]["content"]
    assert clip["format"]["sample_rate"] == 16000 and len(clip["audio_url"]) < 120000
    assert "Syllabraid" in text["text"]
    assert doc["words"][0]["text"] == " b"
    assert 0 < doc["reserved_usd"] <= 0.5
    assert not run(monkeypatch, tmp_path)[0]


@pytest.mark.parametrize(
    "mode,cost", [("offline", 0.5), ("hybrid", 0.001), ("fast", 1), ("accurate", 1)]
)
def test_no_spend(monkeypatch, tmp_path, mode, cost):
    calls, doc = run(monkeypatch, tmp_path, cost, mode)
    assert not calls and doc["reserved_usd"] == 0


def test_invalid_retain(monkeypatch, tmp_path):
    calls, doc = run(monkeypatch, tmp_path, bad=True)
    assert len(calls) == 1 and doc["words"][0]["text"] == " a"
    assert doc["reserved_usd"] > 0
    (tmp_path / "chunk-0.json").unlink()
    assert not run(monkeypatch, tmp_path, budget=doc["reserved_usd"] + 0.001)[0]
