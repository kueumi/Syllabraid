"""Portable replay. Run once per transcript in a clean process without a reference."""

from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

from syllabraid_proof import analyze, plan
from syllabraid_proof.intervals import fill, grid, optimize

BUDGETS = (1, 2, 5, 10, 20)
LARGE = 150_000_000


def peak():
    if os.name == "nt":
        import psutil

        return psutil.Process().memory_info().peak_wset
    if sys.platform.startswith("linux"):
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) * 1024
    import resource

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def measure(fn):
    wall, cpu = time.perf_counter(), time.process_time()
    result = fn()
    return result, {
        "cpu": time.process_time() - cpu,
        "elapsed": time.perf_counter() - wall,
        "peak": peak(),
    }


def blocks(queue):
    return sorted((round(c["start"] * 10), round(c["end"] * 10)) for c in queue)


def truncate(queue, cap):
    chosen = []
    for clip in queue:
        cost = round(clip["seconds"] * 10) + 20
        if cost > cap:
            break
        chosen.append(clip)
        cap -= cost
    return blocks(chosen)


def replay(root: Path, uid: str, model: str):
    source = json.loads((root / f"{uid}-{model}.json").read_bytes())
    duration = source["duration"]
    meta = {
        "id": uid,
        "model": model,
        "seconds": duration,
        "sha": source["sha"],
        "asr": {k: source[k] for k in ("cpu", "wall_sum", "peak")},
        "start_peak": peak(),
    }
    # Keep scores private until the independent reference pass.
    schedules = {}
    docs = {}
    for key, audio in [("text", None), ("wave", root / (uid + ".wav"))]:
        doc, meta[key] = measure(
            lambda audio=audio: analyze(source["words"], language="en", duration=duration, audio=audio)
        )
        docs[key] = doc
        for p in BUDGETS:
            budget = duration * p / 100
            cap = math.floor(budget * 10 + 1e-7)
            rows = schedules.setdefault(str(p), {})

            def record(name, fn, context=0.4, switch=0, cap=cap, rows=rows):
                (spans, method), timing = measure(fn)
                if sum(b - a + switch for a, b in spans) > cap:
                    raise ValueError(f"{name} exceeded cap")
                rows[name] = {
                    "blocks": spans,
                    "context": context,
                    "method": method,
                    "switch": switch,
                    **timing,
                }

            def schedule(name, context=0.4, switch=0, record=record, budget=budget, doc=doc, **options):
                def call():
                    result = plan(doc, budget, context=context, switch_seconds=switch / 10, **options)
                    return blocks(result["queue"]), result["method"]

                record(name, call, context, switch)

            schedule(key)
            if key != "text":
                continue
            words = doc["words"]

            def lowest(words=words, cap=cap):
                return fill(
                    grid(words, duration),
                    sorted(range(len(words)), key=lambda i: words[i]["confidence"]),
                    cap,
                ), "rank"

            record("lowest", lowest)
            record("prefix", lambda cap=cap: ([(0, cap)], "chronological"))
            if p != 5:
                continue
            exact, timing = measure(
                lambda doc=doc, budget=budget: plan(doc, budget, method="exact", max_cells=LARGE)
            )
            rows["exact"] = {
                "blocks": blocks(exact["queue"]),
                "context": 0.4,
                "switch": 0,
                "method": exact["method"],
                **timing,
            }
            record(
                "truncated",
                lambda exact=exact, cap=cap: (truncate(exact["queue"], cap), "prefix of exact"),
                switch=20,
            )
            schedule("switch", switch=20, method="exact", max_cells=LARGE)
            schedule("greedy", method="greedy")
            schedule("short", context=0.2)
            schedule("long", context=1.0)
            schedule("priority", importance=1)
            record(
                "raw",
                lambda words=words, cap=cap: optimize(
                    grid(words, duration),
                    [1 - w["confidence"] for w in words],
                    cap,
                    method="exact",
                    max_cells=LARGE,
                ),
            )
    meta["peak"] = peak()
    (root / f"{uid}-{model}.plans").write_text(
        json.dumps({"meta": meta, "schedules": schedules, "docs": docs}, allow_nan=False),
        encoding="utf8",
    )


if __name__ == "__main__":
    replay(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
