"""How many actual edits fall inside a review time budget? Do not assume reviewers correct all of them."""

from __future__ import annotations

from syllabraid.routing import allocate


def simulation(rows: list[dict], model: str, fraction: float = 0.1) -> dict:
    seconds = [r["duration"] for r in rows]
    costs = sum(seconds)
    budget = fraction * costs
    outputs = [r[r["picks"][model]] for r in rows]
    total = sum(x["we"] for x in outputs)
    emitted = sum(sum(x["labels"]) for x in outputs)
    data = {}
    for name, gains in (
        ("raw", [sum(r["raw"]) for r in outputs]),
        ("fitted", [sum(r["p"]) for r in outputs]),
        ("any error", [r["segment"] for r in outputs]),
        ("oracle", [r["we"] for r in outputs]),
    ):
        chosen = allocate(seconds, gains, budget)
        data[name] = {
            "n": len(chosen),
            "seconds": sum(seconds[i] for i in chosen),
            "edit_recall": sum(outputs[i]["we"] for i in chosen) / max(total, 1),
            "emitted_recall": sum(sum(outputs[i]["labels"]) for i in chosen) / max(emitted, 1),
        }
    return data
