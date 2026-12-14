from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from syllabraid import models
from syllabraid.server import app

WEB = Path("syllabraid/web")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SYLLABRAID_HOME", str(tmp_path))
    monkeypatch.setattr(models, "check", lambda *a: pytest.fail("Model requested"))
    with TestClient(app, base_url="http://127.0.0.1", headers={"X-Syllabraid": "1"}) as c:
        yield c


def test_demo_persistence_and_revision(client):
    assert client.post("/api/demo", headers={"Origin": "https://example.com"}).status_code == 403
    job = client.post("/api/demo").json()
    root = "/api/jobs/" + job["id"]
    data = client.get(root + "/result").json()
    url = root + "/proof"
    info = client.post(url, json={}).json()
    assert info["plan"]["listening_seconds"] <= 10
    cue = info["plan"]["queue"][0]["cue"]
    req = {
        "action": "save",
        "position": 0,
        "revision": 0,
        "changes": [{"index": cue, "text": "Edited"}],
        "corrected": True,
    }
    assert (
        client.post(url, json={**req, "changes": [{"index": 4321, "text": "oops"}]}).status_code == 422
    )
    saved = client.post(url, json=req).json()
    assert saved["progress"]["completed"] == 1
    assert saved["plan"]["listening_seconds"] + saved["progress"]["spent"] <= 10
    assert client.post(url, json=req).status_code == 409
    assert client.post(url, json={}).json() == saved
    assert (
        client.post(url, json={"action": "configure", "seconds": 0.1, "revision": 1}).json()["plan"][
            "queue"
        ]
        == []
    )
    state = client.get(root + "/result").json()
    assert state["words"] == data["words"]
    assert state["proofreading"]["feedback"]
    assert client.post(url, json={"action": "reset", "revision": 2}).is_success
    assert "Edited" in client.get(root + "/export/txt").text
    assert client.patch(root + "?revision=0", json=[{"index": 0, "text": "old"}]).status_code == 409
    client.patch(root, json=[{"index": 0, "text": "manual"}])
    assert client.post(url, json={**req, "revision": 3}).status_code == 409
    assert client.delete(root).is_success


def test_external_pair(client):
    for raw in [b"bad format", b"start,end,text\n1,45,too long"]:
        r = client.post(
            "/api/import",
            files={
                "file": ("test.flac", (WEB / "sample.flac").read_bytes()),
                "transcript": ("words.csv", raw),
            },
        )
        assert r.status_code == 422
        assert not client.get("/api/status").json()["jobs"]
    source = '[{"text":"Professor","start":0.5,"end":1.0,"confidence":0.60}]'
    job = client.post(
        "/api/import",
        files={
            "file": ("test.flac", (WEB / "sample.flac").read_bytes()),
            "transcript": ("words.json", source.encode()),
        },
    ).json()
    root = "/api/jobs/" + job["id"]
    resp = client.post(root + "/proof", json={"action": "configure", "seconds": 3, "revision": 0})
    assert resp.json()["plan"]["queue"][0]["target"] == "Professor"
    assert resp.json()["quality"]["estimated_words"] == 1
    assert client.get(root + "/export/txt").text.strip() == "Professor"


def test_transcript_only(client):
    r = client.post("/api/import", files={"transcript": ("notes.txt", b"try try again")})
    assert r.json()["prompts"][0]["line"] == 1
    data = {"transcript": ("caption.vtt", b"WEBVTT\n\n00:00.200 --> 00:02.000\nSample cue")}
    view = client.post("/api/import", files=data, data={"seconds": 4}).json()
    assert view["quality"]["estimated_words"] == 0
    assert view["plan"]["queue"][0]["text"] == "Sample cue"
    assert not client.get("/api/status").json()["jobs"]


def test_switch_cost_and_cache(client, monkeypatch):
    from syllabraid import proof

    url = "/api/jobs/" + client.post("/api/demo").json()["id"] + "/proof"
    first = client.post(
        url, json={"action": "configure", "seconds": 15, "revision": 0, "switch_seconds": 2}
    ).json()
    assert first["quality"]["profile"].endswith("-text")
    assert first["plan"]["charged_seconds"] <= 15
    original = proof.replan
    calls = []

    def count(*args, **kwargs):
        calls.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(proof, "replan", count)
    new = client.post(url, json={"action": "skip", "revision": 1}).json()
    assert new["progress"]["spent"] == first["plan"]["queue"][0]["seconds"] + 2
    assert client.post(url, json={}).json() == new
    assert len(calls) == 1
