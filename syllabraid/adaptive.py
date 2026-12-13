"""Plan a recording as a whole so a quiet introduction cannot spend the lecture's entire budget."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import numpy as np

from . import audio, models, routing
from .config import Hypothesis, Settings, Word
from .consensus import mark, reconcile


def clip_bounds(windows, index, length):
    a, b = windows[index]
    left = max(0, a - audio.RATE // 2)
    right = min(length, b + audio.RATE // 2)
    lo = (windows[index - 1][1] + a) // 2 if index else 0
    hi = (b + windows[index + 1][0]) // 2 if index + 1 < len(windows) else length + 1
    return left, right, lo, hi


def recover(item: dict) -> Hypothesis:
    return Hypothesis(**{**item, "words": [Word(**w) for w in item["words"]]})


def first_pass(
    raw: np.ndarray,
    windows: list,
    s: Settings,
    cache: Path,
    progress: Callable[[float, str], None],
    cancel: Callable[[], None],
) -> tuple[dict, list[dict]]:
    from .engine import read, save

    params = routing.profile()
    identity = hashlib.sha256(
        json.dumps([params, s.model_dump(), windows], sort_keys=True).encode()
    ).hexdigest()
    stamp = cache / "policy.json"
    if stamp.exists() and read(stamp) != identity:
        raise ValueError("Routing policy changed. Start a new job to avoid mixing predictions.")
    if not stamp.exists():
        save(stamp, identity)
    signals = []
    quotes = []

    def waveform(i):
        a, b, _, _ = clip_bounds(windows, i, len(raw))
        x = audio.samples(raw[a:b])
        return audio.reduce_noise(x) if s.denoise else x

    for i in range(len(windows)):
        cancel()
        if i % 20 == 0:
            progress(0.05 + 0.05 * i / len(windows), "Estimating window costs")
        x = waveform(i)
        signal = routing.acoustics(x)
        signals.append(signal)
        quotes.append(routing.quote(len(x) / audio.RATE, signal, params))
    names, limit, balance = routing.plan(quotes, s.effort, s.reserve)
    timings = []
    cpu_times = []
    risks = []

    def run(i, name):
        cancel()
        path = cache / f"decode-{i}-{name}.json"
        if path.exists():
            return read(path)
        x = waveform(i)
        start = time.perf_counter()
        cpu_start = time.process_time()
        h = models.decode(name, s, x, 1)
        cpu = time.process_time() - cpu_start
        elapsed = time.perf_counter() - start
        mark(h, s.threshold)
        evidence = routing.estimate(h, quotes[i].seconds, signals[i], params)
        pack = {"candidate": asdict(h), "risk": evidence, "seconds": elapsed, "cpu_seconds": cpu}
        save(path, pack)
        return pack

    for i, name in enumerate(names):
        progress(0.10 + 0.66 * i / len(names), f"First pass {i + 1} of {len(names)} · {name}")
        data = run(i, name)
        risks.append(data["risk"])
        timings.append(data["seconds"])
        cpu_times.append(data.get("cpu_seconds"))
    changed = routing.rescue(quotes, names, risks, balance) if s.reserve else set()
    for pos, i in enumerate(sorted(changed)):
        progress(0.76 + 0.11 * pos / len(changed), f"Checking {pos + 1} of {len(changed)}")
        second = run(i, "parakeet")
        timings[i] += second["seconds"]
        cpu_times[i] = (
            cpu_times[i] + second["cpu_seconds"]
            if cpu_times[i] is not None and "cpu_seconds" in second
            else None
        )
    routes = []
    for i, (q, name) in enumerate(zip(quotes, names, strict=True)):
        cost = getattr(q, name) + (q.parakeet if i in changed else 0.0)
        routes.append(
            {
                "initial": name,
                "final": "parakeet" if i in changed else name,
                "quote": asdict(q),
                "predicted_cpu": cost,
                "decoder_seconds": timings[i],
                "decoder_cpu_seconds": cpu_times[i],
                "first_error_probability": risks[i]["any_error"],
                "retry_gain": risks[i]["recoverable"],
            }
        )
    total = sum(d["predicted_cpu"] for d in routes)
    if total > limit + 1e-6:
        raise RuntimeError("Policy exceeded its allocation")
    return {
        "profile": params["version"],
        "policy_sha256": identity,
        "estimated_ceiling": limit,
        "predicted_cpu": total,
        "retries": len(changed),
        "decoder_seconds": sum(timings),
        "decoder_cpu_seconds": sum(cpu_times) if None not in cpu_times else None,
    }, routes


def chosen(cache: Path, index: int, route: dict, bounds: tuple) -> tuple:
    """Use the entire expert sequence on retry, preserving aligned alternatives for inspection."""
    from .engine import read

    left, _, lo, hi = bounds

    def load(name):
        data = read(cache / f"decode-{index}-{name}.json")
        h = recover(data["candidate"])
        mask = [lo <= w.mid * audio.RATE + left < hi for w in h.words]
        risk = data["risk"]
        risk["word_error"] = [p for p, ok in zip(risk["word_error"], mask, strict=True) if ok]
        h.words = [w for w, ok in zip(h.words, mask, strict=True) if ok]
        return h, risk

    final, risk = load(route["final"])
    candidates = [final]
    decisions = []
    if route["initial"] != route["final"]:
        first, _ = load(route["initial"])
        candidates.append(first)
        _, decisions = reconcile(candidates)
        cursor = 0
        for d in decisions:
            d["offset"] += cursor
            # Map the run to the retained expert's actual word positions.
            count = d.pop("primary_length")
            cursor += count - d["length"]
            d.update(selected=0, length=count)
            for w in final.words[d["offset"] : d["offset"] + count]:
                w.flags.append("disputed")
            if not count and final.words:
                final.words[min(d["offset"], len(final.words) - 1)].flags.append("possible omission")
    return candidates, final.words, decisions, risk
