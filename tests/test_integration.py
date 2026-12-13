import io
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from syllabraid import audio, jobs, models
from syllabraid.config import Hypothesis, Settings, Word
from syllabraid.server import app

SAMPLE = Path(__file__).parents[1] / "syllabraid/web/sample.flac"


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.setenv("SYLLABRAID_HOME", str(tmp_path))
    monkeypatch.setattr(models, "check", lambda s: None)
    monkeypatch.setattr(
        models, "decode", lambda *args: Hypothesis("test", [Word(" hello", 0, 1, 0.99)])
    )
    return tmp_path


def test_cancel_resume(local):
    uid = jobs.create("example.flac", io.BytesIO(SAMPLE.read_bytes()), Settings())
    (jobs.path(uid) / "cancel").touch()
    with pytest.raises(jobs.Cancelled):
        jobs.run(uid)
    assert jobs.all_jobs()[0]["status"] == "cancelled"
    jobs.resume(uid)
    assert jobs.run(uid)["segments"][0]["text"] == "hello"
    assert jobs.all_jobs()[0]["status"] == "done"
    with pytest.raises(ValueError):
        jobs.path("../malformed")


def test_ui(local):
    headers = {"X-Syllabraid": "1"}
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.get("/").status_code == 200
        assert client.get("/api/status", headers={"Host": "example.com"}).status_code == 403
        assert client.post("/api/jobs").status_code == 403
        assert (
            client.post("/api/jobs", headers={**headers, "Origin": "https://example.com"}).status_code
            == 403
        )
        r = client.post(
            "/api/jobs",
            files={"file": ("test.flac", SAMPLE.read_bytes())},
            data={"settings": "{}"},
            headers=headers,
        )
        url = "/api/jobs/" + r.json()["id"]
        for _ in range(100):
            if client.get("/api/status").json()["jobs"][0]["status"] == "done":
                break
            time.sleep(0.05)
        assert client.get(url + "/result").json()["segments"][0]["text"] == "hello"
        assert client.get(url + "/audio", headers={"Range": "bytes=0-3"}).content == b"RIFF"
        assert client.patch(url, json=[{"index": 0, "text": "edited"}], headers=headers).is_success
        assert client.get(url + "/export/txt").text == "edited\n"
        assert client.get(url + "/result").json()["words"][0]["text"] == " hello"
        assert client.delete(url, headers=headers).is_success
        assert client.get(url + "/result").status_code == 404


@pytest.mark.parametrize("fmt", ["mp3", "mp4", "m4a", "wav", "webm", "flac"])
def test_media(tmp_path, fmt):
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg required to generate fixtures")
    target = tmp_path / f"sample.{fmt}"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(SAMPLE), str(target)], check=True)
    path = tmp_path / "output.wav"
    audio.convert(target, path)
    assert 5 < len(audio.pcm(path)) / audio.RATE < 6


@pytest.mark.skipif(not os.getenv("SYLLABRAID_REAL"), reason="Uses separately installed models")
@pytest.mark.parametrize("name", ["base.en", "parakeet"])
def test_real(name, tmp_path):
    from syllabraid.engine import process

    audio.convert(SAMPLE, tmp_path / "a.wav")
    s = Settings(model=name, mode="fast", language="en", speakers=1, device="cpu")
    doc = process(audio.pcm(tmp_path / "a.wav"), s, tmp_path)
    assert "gospel" in " ".join(x["text"] for x in doc["segments"]).lower()
    assert doc["turns"][0]["speaker"] == "Speaker 1"
