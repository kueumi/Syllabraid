"""Private pilot operations using only Python 3.11+. No network or individual output."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ORDER = {
    1: (("A", "ordinary"), ("B", "assisted")),
    2: (("B", "assisted"), ("A", "ordinary")),
    3: (("A", "assisted"), ("B", "ordinary")),
    4: (("B", "ordinary"), ("A", "assisted")),
}
ACTIVITY = [
    f"{key}_seconds" for key in ("listening", "transition", "reading", "typing", "navigation", "other")
]
SURVEY = {
    "usability_1_7": (1, 7),
    "confidence_1_7": (1, 7),
    "mental_effort_0_10": (0, 10),
    "time_pressure_0_10": (0, 10),
    "frustration_0_10": (0, 10),
}
FIELDS = [
    "elapsed_seconds",
    "final_wer",
    "net_edits_per_minute",
    "meaning_errors",
    *ACTIVITY,
    "clip_starts",
    "replays",
    *SURVEY,
]


def order(blocks):
    rng = random.SystemRandom()
    return [seq for _ in range(blocks) for seq in rng.sample(list(ORDER), 4)]


def check(row):
    r = dict(row)
    seq = int(r["sequence"])
    period = int(r["period"])
    if (
        not r["code"].strip()
        or seq not in ORDER
        or period not in (1, 2)
        or (r["stimulus"], r["condition"]) != ORDER[seq][period - 1]
    ):
        raise ValueError("Missing code or inconsistent assignment")
    for key in ["elapsed_seconds", "pause_seconds", *ACTIVITY]:
        value = float(r[key])
        if not math.isfinite(value) or value < 0:
            raise ValueError("Invalid time")
        r[key] = value
    t = r["elapsed_seconds"]
    if not 0 < t <= 360 or abs(sum(r[k] for k in ACTIVITY) - t) > 0.01:
        raise ValueError("Activity time must add up to active elapsed time")
    for key in (
        "finished",
        "timeout",
        "reference_words",
        "initial_edits",
        "final_edits",
        "meaning_errors",
        "clip_starts",
        "replays",
        *SURVEY,
    ):
        if key in (*SURVEY, "meaning_errors") and r[key] == "":
            r[key] = None
            continue
        val = int(r[key])
        lo, hi = SURVEY.get(key, (0, math.inf))
        if not lo <= val <= hi:
            raise ValueError("Invalid count or rating")
        r[key] = val
    if not r["reference_words"] or r["finished"] + r["timeout"] != 1 or (r["timeout"] and t != 360):
        raise ValueError("Invalid reference size or completion")
    r["final_wer"] = r["final_edits"] / r["reference_words"]
    r["net_edits_per_minute"] = (r["initial_edits"] - r["final_edits"]) * 60 / t
    return r


def quantile(xs, p):
    index = (len(xs) - 1) * p
    i = int(index)
    return xs[i] + (index - i) * (xs[min(i + 1, len(xs) - 1)] - xs[i])


def profile(records):
    out = {
        "rows": len(records),
        "timeouts": sum(r["timeout"] for r in records),
        "finished": sum(r["finished"] for r in records),
    }
    for key in FIELDS:
        xs = sorted(r[key] for r in records if r[key] is not None)
        out[key] = {"n": len(xs), "missing": len(records) - len(xs)}
        if xs:
            out[key].update(mean=mean(xs), quartiles=[quantile(xs, p) for p in (0.25, 0.5, 0.75)])
    return out


def paired(pairs, key):
    groups = defaultdict(list)
    for a, b in pairs:
        if a[key] is not None and b[key] is not None:
            groups[int(a["sequence"])].append(a[key] - b[key])
    diffs = [d for rows in groups.values() for d in rows]
    result = {"n": len(diffs), "mean": mean(diffs) if diffs else None, "interval": None}
    # One unit in any stratum gives artificially zero within-stratum variance.
    if len(groups) == 4 and min(map(len, groups.values())) >= 2:
        rng = random.Random(31003)
        samples = sorted(
            sum(sum(rng.choices(g, k=len(g))) for g in groups.values()) / len(diffs)
            for _ in range(10000)
        )
        result["interval"] = [quantile(samples, p) for p in (0.025, 0.975)]
    return result


def summary(rows):
    by_code = defaultdict(dict)
    checked = []
    for idx, row in enumerate(rows, 2):
        try:
            r = check(row)
            periods = by_code[r["code"]]
            if r["condition"] in periods or any(
                old["sequence"] != r["sequence"] for old in periods.values()
            ):
                raise ValueError("Assignment changed or repeated")
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError(f"Invalid or inconsistent observation on CSV line {idx}") from None
        periods[r["condition"]] = r
        checked.append(r)
    if not checked:
        raise ValueError("No observations. No study results available.")
    pairs = [(v["assisted"], v["ordinary"]) for v in by_code.values() if len(v) == 2]
    incomplete = Counter(next(iter(v.values()))["sequence"] for v in by_code.values() if len(v) == 1)
    return {
        "participants": len(by_code),
        "complete_pairs": len(pairs),
        "incomplete_by_sequence": dict(incomplete),
        "deviations": sum(bool(r["protocol_deviation"]) for r in checked),
        "within_assisted_minus_ordinary": {key: paired(pairs, key) for key in FIELDS},
        "groups": {
            field: {
                k: profile([r for r in checked if r[field] == k])
                for k in sorted({r[field] for r in checked})
            }
            for field in ["condition", "period", "stimulus"]
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--blocks", type=int, help="Generate concealed random order in blocks of four")
    group.add_argument("--observations", type=Path, help="Summarize a private filled CSV")
    args = p.parse_args()
    if args.blocks is not None:
        if args.blocks <= 0:
            p.error("Specify positive number of blocks")
        print(*order(args.blocks), sep="\n")
    else:
        with args.observations.open(encoding="utf-8-sig", newline="") as f:
            try:
                print(json.dumps(summary(csv.DictReader(f)), indent=2, allow_nan=False))
            except ValueError as exc:
                p.error(str(exc))
