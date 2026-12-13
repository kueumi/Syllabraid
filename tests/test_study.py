import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from benchmarks import figures, study
from benchmarks.assess import series
from benchmarks.listening import simulation
from benchmarks.transfer import select_turbo


def test_bootstrap_holds_utterances_together():
    rows = [
        {"id": i, "nw": 2, "we": i, "cpu": 2, "speaker": speaker, "split": split}
        for i, (speaker, split) in enumerate(
            [("a", "clean"), ("a", "clean"), ("b", "clean"), ("c", "other")]
        )
    ]
    bootstrap = study.cluster_weights(rows, 40)
    weights, owners = bootstrap
    assert weights.shape == (40, 3)
    assert owners[0] == owners[1]
    assert np.all(weights[:, -1] == 1)
    assert np.all(weights[:, :2].sum(axis=1) == 2)
    assert study.paired(rows, rows, bootstrap)["wer"] == [0.0, 0.0, 0.0]
    changed = [dict(r, we=r["we"] + 1, cpu=1) for r in rows]
    assert study.paired(changed, rows, bootstrap)["wer"] == [50.0, 50.0, 50.0]
    assert study.paired(changed, rows, bootstrap)["cpu"] == [-50.0, -50.0, -50.0]
    with pytest.raises(ValueError):
        study.paired(rows, rows[::-1], bootstrap)


def test_select_balanced(tmp_path: Path):
    p = tmp_path / "data"
    with p.open("w") as fp:
        for part in ["fit", "cal", "test"]:
            for split in ("test-clean", "test-other"):
                for noise in (None, 5, 15):
                    for i in range(6):
                        print(
                            json.dumps({"part": part, "split": split, "snr": noise, "index": i}),
                            file=fp,
                        )
    sample = list(select_turbo(p))
    assert len(sample) == 18
    assert all(r["index"] < 3 and r["part"] == "test" for r in sample)


def test_public_measurements():
    rows = study.read("ami")
    assert len(rows) == 22
    assert sum(r["nw"] for r in rows) == 291
    assert study.summary(series(rows, "parakeet"))["we"] == 94
    assert study.summary(series(rows, "route75"))["we"] == 116
    for v in simulation(rows, "route75").values():
        assert v["seconds"] <= sum(r["duration"] for r in rows) * 0.1
        assert 0 <= v["edit_recall"] <= 1
    assert all(k not in r for r in rows for k in ("audio", "text"))
    metrics = {
        "main": {k: study.summary(s) for k, s in study.schedules(rows).items()},
        "calibration": {"LibriSpeech": study.calibration(rows)},
    }
    for fn in [figures.frontier, figures.calibration]:
        root = ET.fromstring(fn(metrics))
        assert root.tag.endswith("svg")


def test_download_verification_and_layout(tmp_path):
    import hashlib
    import io
    import tarfile

    from benchmarks.acquire import DATA, SHA, download, extract_libri

    assert set(SHA) == {name for panel in DATA.values() for name in panel}
    archive = tmp_path / "dev-clean.tar.gz"
    with tarfile.open(archive, "w:gz") as t:
        for path in [
            "LibriSpeech/dev-clean/1/2/1-2.trans.txt",
            "LibriSpeech/dev-clean/1/2/1-2-0000.flac",
            "LibriSpeech/README",
        ]:
            entry = tarfile.TarInfo(path)
            entry.size = 4
            t.addfile(entry, io.BytesIO(b"test"))
    assert hashlib.sha256(archive.read_bytes()).hexdigest() != SHA[archive.name]
    with pytest.raises(ValueError, match="Digest mismatch"):
        download("", archive, True)
    extract_libri(archive)
    assert (tmp_path / "LibriSpeech/dev-clean/1/2/1-2-0000.flac").read_bytes() == b"test"
    assert not (tmp_path / "LibriSpeech/README").exists()


def test_frozen_study_integrity():
    test = study.read("panel")
    cal = study.read("cal")
    assert len(test) == 1000 and len(cal) == 160
    for key in ("id", "speaker"):
        assert not {r[key] for r in test} & {r[key] for r in cal}
    assert len({r["speaker"] for r in test}) == 73
    assert sum(r["nw"] for r in test) == 19365
    assert all("text" not in r and "audio" not in r for r in test)
    runs = study.schedules(test)
    assert sum(r["we"] for r in runs["route75"]) == 1649
    assert sum(r["we"] for r in runs["parakeet"]) == 1355
    assert study.budget(test, "route75")[1:] == (906, 0)
