"""Fit on development speakers. Recalibrate logits on separate speakers. Never read test decodes here."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from rapidfuzz.distance import Levenshtein
from scipy.optimize import minimize, nnls
from scipy.special import expit

from syllabraid import audio
from syllabraid import routing as rt
from syllabraid.config import Hypothesis, Word, render
from syllabraid.consensus import mark

from .metrics import errors, normalize
from .run import noisy


def labels(reference: str, h: Hypothesis) -> list[int]:
    """Emitted word errors. Deletions enter window WER but have no emitted unit."""
    ref = normalize(reference).split()
    hyp = []
    owners = []
    for i, w in enumerate(h.words):
        parts = normalize(w.text).split()
        hyp.extend(parts)
        owners.extend([i] * len(parts))
    mistakes = [0] * len(h.words)
    for op, _, __, a, b in Levenshtein.opcodes(ref, hyp):
        if op != "equal":
            for i in owners[a:b]:
                mistakes[i] = 1
    return mistakes


def records(root: Path, part: str):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "clip.wav"
        for line in (root / "panel.jsonl").read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            if r["part"] != part:
                continue
            data = json.loads((root / "evidence" / (r["id"] + ".json")).read_text())
            assert data["id"] == r["id"] and data["snr"] == r["snr"]
            audio.convert(Path(r["audio"]), path)
            raw = audio.pcm(path)
            if r["snr"] is not None:
                raw = noisy(raw, r["snr"], r["id"])
            signal = rt.acoustics(audio.samples(raw))
            assert len(raw) / audio.RATE == data["duration"]
            del raw
            for model in ("tiny", "parakeet"):
                run = data["runs"][model]
                src = run.pop("h")
                h = Hypothesis(src["source"], [Word(**w) for w in src["words"]], src["language"])
                mark(h, 0.78)
                run.update(
                    hyp=h,
                    word=rt.token_features(h),
                    labels=labels(r["text"], h),
                    window=rt.window_features(h, data["duration"], signal),
                    **errors(r["text"], render(h.words)),
                )
            yield {**r, **data, "signal": signal}


def logistic(x, y, ridge: float):
    x = np.column_stack([np.ones(len(x)), x])
    y = np.asarray(y)

    def objective(theta):
        logits = x @ theta
        loss = np.sum(np.logaddexp(0, logits) - y * logits) + ridge * np.sum(theta[1:] ** 2) / 2
        grad = x.T @ (expit(logits) - y)
        grad[1:] += ridge * theta[1:]
        return loss, grad

    solution = minimize(objective, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B")
    if not solution.success:
        raise RuntimeError(solution.message)
    return solution.x


def fit(xs, ys, cal=None):
    x = np.asarray(xs)
    mu = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-7] = 1
    x = np.clip((x - mu) / scale, -4, 4)
    y = np.asarray(ys)
    out = {"mean": mu.tolist(), "scale": scale.tolist()}
    if cal is None:
        # Penalize unstable directions in this small development sample.
        bias = y.mean()
        beta = np.linalg.solve(x.T @ x + len(y) * 0.2 * np.eye(x.shape[1]), x.T @ (y - bias))
    else:
        bias, *beta = logistic(x, y, 8.0)
    out.update(bias=float(bias), coef=list(map(float, beta)))
    if cal is not None:
        scores = np.asarray([rt.linear(out, f) for f in cal[0]])
        out["platt"] = logistic(scores[:, None], cal[1], 1.0).tolist()
    return out


def train(dev, cal):
    if any(r["part"] != "fit" for r in dev) or any(r["part"] != "cal" for r in cal):
        raise ValueError("Only use the locked fit and calibration partitions")
    for field in ["speaker", "id"]:
        if {r[field] for r in dev} & {r[field] for r in cal}:
            raise ValueError("Data leakage")
    gain = [r["runs"]["tiny"]["we"] - r["runs"]["parakeet"]["we"] for r in dev]
    seconds = np.array([r["duration"] for r in dev])
    params = {
        "version": "en-cpu-1",
        "gain": fit([[np.log1p(r["duration"]), *r["signal"]] for r in dev], gain / seconds),
        "rescue": fit([r["runs"]["tiny"]["window"] for r in dev], gain),
    }
    for n in ["tiny", "parakeet"]:
        a, b = [[r["runs"][n] for r in rows] for rows in [dev, cal]]
        costs = nnls(np.column_stack([np.ones(len(dev)), seconds]), [r["cpu"] for r in a])[0]
        train_words, test_words = [
            ([f for r in batch for f in r["word"]], [y for r in batch for y in r["labels"]])
            for batch in (a, b)
        ]
        params[n] = {
            "cost": costs.tolist(),
            "edits": fit([r["window"] for r in a], [r["we"] for r in a]),
            "word": fit(*train_words, cal=test_words),
            "segment": fit(
                [r["window"] for r in a],
                [int(r["we"] > 0) for r in a],
                ([r["window"] for r in b], [int(r["we"] > 0) for r in b]),
            ),
        }
    return params


if __name__ == "__main__":
    root = Path(sys.argv[1])
    model = train(list(records(root, "fit")), list(records(root, "cal")))
    print(json.dumps(model, sort_keys=True, indent=2, allow_nan=False))
