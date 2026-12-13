"""Aggregate micro rates. Resample whole speakers, preserving pairs."""

import json
import sys
from pathlib import Path

import numpy as np


def summarize(rows):
    def total(k):
        return sum(x.get(k, 0) for x in rows)

    def rate(a, b):
        return total(a) / total(b) if total(b) else None

    return {
        "clips": len(rows),
        "seconds": total("duration"),
        "wall": total("time"),
        "rtf": rate("time", "duration"),
        "errors": total("we"),
        "words": total("nw"),
        "wer": rate("we", "nw"),
        "cer": rate("ce", "nc"),
        "max_rss_mib": max(x["rss"] for x in rows) / 2**20,
        "max_gpu_mib": max(x["gpu_mib"] or 0 for x in rows) or None,
        "api_usd_per_hour": rate("api_usd", "duration") * 3600,
        "false_speech_rate": rate("nonempty_silences", "silent_windows"),
        "der": rate("diarization_error", "speaker_seconds"),
        "timing_mae": total("timestamp_abs") / (2 * total("matched")) if total("matched") else None,
        "timing_coverage": rate("matched", "timed"),
        "passes": total("passes"),
    }


def compare(base, other):
    groups = {}
    if len(base) != len(other) or not base:
        raise ValueError("Unequal or empty trial lists")
    for a, b in zip(base, other):
        if any(a[k] != b[k] for k in ("id", "speaker", "split", "nw", "snr", "duration")):
            raise ValueError("Unpaired trials")
        z = groups.setdefault(a["speaker"], np.zeros(2))
        z += [a["we"] - b["we"], a["nw"]]
    mat = np.stack(list(groups.values()))
    rng = np.random.default_rng(431)
    deltas = []
    for _ in range(10000):
        x, y = mat[rng.integers(len(mat), size=len(mat))].sum(0)
        if y:
            deltas.append(100 * x / y)
    gain, words = mat.sum(0)
    extra = sum(y["time"] - x["time"] for x, y in zip(base, other))
    return {
        "groups": len(groups),
        "wer_reduction_pp": 100 * gain / words if words else None,
        "ci95_pp": np.percentile(deltas, [2.5, 97.5]).tolist() if deltas else None,
        "errors_saved_per_extra_minute": 60 * gain / extra if extra > 0 else None,
    }


if __name__ == "__main__":
    trials = []
    for path in sys.argv[1:]:
        rows = [json.loads(s) for s in Path(path).read_text().splitlines()]
        print(path, json.dumps(summarize(rows), indent=2))
        for prev, trial in trials:
            print("vs", prev, json.dumps(compare(trial, rows)))
        trials.append((path, rows))
