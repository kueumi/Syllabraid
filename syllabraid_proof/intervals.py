"""Fixed-grid selection with exact shared-context accounting. No external dependencies."""

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Sequence

Span = tuple[int, int]


class ExactLimitError(ValueError):
    """The caller requested exact scheduling over its configured memory limit."""


def grid(words: Sequence[dict], duration: float, context: float = 0.4) -> list[Span]:
    """Round padded word intervals outwards to 100 ms, bounded by whole ticks in the file."""
    if not math.isfinite(context) or not 0 <= context <= 30:
        raise ValueError("Context must be 0–30 seconds")
    stop = math.floor(duration * 10 + 1e-7)
    if not stop and words:
        raise ValueError("Audio must span at least 100 ms")
    result = []
    for w in words:
        a = min(stop - 1, max(0, math.floor((w["start"] - context) * 10 + 1e-7)))
        b = min(stop, max(a + 1, math.ceil((w["end"] + context) * 10 - 1e-7)))
        result.append((a, b))
    return result


def union(spans: Sequence[Span], selected: Sequence[int]) -> list[Span]:
    result = []
    for i in sorted(selected):
        a, b = spans[i]
        if result and a <= result[-1][1]:
            result[-1] = (result[-1][0], max(b, result[-1][1]))
        else:
            result.append((a, b))
    return result


def covered(spans: Sequence[Span], blocks: Sequence[Span]) -> list[int]:
    j = 0
    out = []
    for i, (a, b) in enumerate(spans):
        while j < len(blocks) and blocks[j][1] <= a:
            j += 1
        if j < len(blocks) and blocks[j][0] <= a and b <= blocks[j][1]:
            out.append(i)
    return out


def fill(spans: Sequence[Span], order: Sequence[int], budget: int) -> list[Span]:
    """Greedy fill. The predecessor and successor determine the exact marginal union cost."""
    chosen = []
    remain = budget
    for i in order:
        pos = bisect_left(chosen, i)
        a, b = spans[i]
        if pos:
            a = max(a, spans[chosen[pos - 1]][1])
        if pos < len(chosen):
            b = min(b, spans[chosen[pos]][0])
        extra = max(0, b - a)
        if extra <= remain:
            remain -= extra
            chosen.insert(pos, i)
    return union(spans, chosen)


def _dp(spans: Sequence[Span], values: Sequence[float], cap: int) -> list[Span]:
    # Bits 0 and 1 respectively indicate that a strictly better path ends here
    # and that the best path ending here was extended from the previous word.
    best = [0.0] * (cap + 1)
    ending = [-math.inf] * (cap + 1)
    pointers = []
    previous = 0
    for (a, b), v in zip(spans, values, strict=True):
        whole = b - a
        delta = b - max(previous, a)
        previous = b
        trace = bytearray(cap + 1)
        # Walk backward. At delta=0 read the previous value before writing.
        for budget in range(cap, delta - 1, -1):
            take = ending[budget - delta]
            full = best[budget - whole] if whole <= budget else -math.inf
            extend = take >= full
            gain = (take if extend else full) + v
            ending[budget] = gain
            if gain > best[budget]:
                best[budget] = gain
                trace[budget] = 1 + 2 * extend
            elif extend:
                trace[budget] = 2
        ending[: min(delta, cap + 1)] = [-math.inf] * min(delta, cap + 1)
        pointers.append(trace)
    choices = []
    forced = False
    for i in reversed(range(len(spans))):
        flag = pointers[i][cap]
        if forced or flag & 1:
            choices.append(i)
            forced = bool(flag & 2)
            a, b = spans[i]
            cap -= b - (max(a, spans[i - 1][1]) if forced else a)
    return union(spans, choices)


def optimize(
    spans: Sequence[Span],
    values: Sequence[float],
    cap: int,
    *,
    method: str = "auto",
    max_cells: int = 8_000_000,
) -> tuple[list[Span], str]:
    if method not in ("auto", "exact", "greedy"):
        raise ValueError("Unknown optimizer")
    if len(spans) != len(values) or cap < 0:
        raise ValueError("Invalid dimensions or budget")
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("Expected finite nonnegative benefits")
    prev = (0, 0)
    for a, b in spans:
        if a < prev[0] or b < prev[1] or b <= a:
            raise ValueError("Expected monotone intervals")
        prev = (a, b)
    active = [i for i, v in enumerate(values) if v > 0 and spans[i][1] - spans[i][0] <= cap]
    all_blocks = union(spans, active)
    if sum(b - a for a, b in all_blocks) <= cap:
        return all_blocks, "all"
    if method == "greedy" or (cap + 1) * len(active) > max_cells:
        if method == "exact":
            raise ExactLimitError(
                f"Exact needs {len(active) * (cap + 1):,} cells, above the {max_cells:,} limit. "
                "Reduce the budget, use auto or raise max_cells if memory allows."
            )
        order = sorted(active, key=lambda i: -values[i] / (spans[i][1] - spans[i][0]))
        return fill(spans, order, cap), "greedy"
    return _dp([spans[i] for i in active], [values[i] for i in active], cap), "exact"


def schedule(
    spans: Sequence[Span],
    values: Sequence[float],
    cap: int,
    *,
    switch: int = 0,
    method: str = "auto",
    max_cells: int = 8_000_000,
) -> tuple[list[Span], str]:
    """Charge switch ticks per block. Bridge gaps cheaper than a new start.

    Extending the right edge of each job by switch ticks converts this cost to a
    union length. The synthetic tail is never played, even at the end of a file.
    """
    if not isinstance(switch, int) or switch < 0:
        raise ValueError("Expected a nonnegative whole number of switch ticks")
    if not switch:
        return optimize(spans, values, cap, method=method, max_cells=max_cells)
    # Validate before extending. A short invalid span must never become playable.
    if any(b <= a for a, b in spans):
        raise ValueError("Expected positive intervals")
    blocks, used = optimize(
        [(a, b + switch) for a, b in spans], values, cap, method=method, max_cells=max_cells
    )
    return [(a, b - switch) for a, b in blocks], used
