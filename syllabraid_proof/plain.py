"""Line-local prompts for untimed text. Never infer timestamps or fitted probabilities."""

from __future__ import annotations

import re
from collections.abc import Iterable
from itertools import islice

from .api import _matches
from .formats import units
from .risk import token

_UNCLEAR = re.compile(
    r"\[(?:inaudible|unclear|unintelligible|\?+)\]|\(inaudible\)|\?{2,}", re.IGNORECASE
)


def inspect_text(text: str, *, glossary: Iterable[str] = (), limit: int = 100) -> dict:
    """Return prompts with 1-based lines and columns, end column exclusive (Unicode characters)."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Supply nonempty plain text")
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Use a positive prompt limit")
    entries = glossary.splitlines() if isinstance(glossary, str) else list(glossary)

    def prompts():
        previous = ""
        for n, line in enumerate(text.splitlines(), 1):

            def mark(reason, a, b, suggestion=None, *, n=n, line=line):
                return {
                    "line": n,
                    "column": a + 1,
                    "end_column": b + 1,
                    "text": line[a:b],
                    "reason": reason,
                    "suggestion": suggestion,
                }

            key = " ".join(line.casefold().split())
            if key and key == previous:
                yield mark("Repeated line", 0, len(line))
            previous = key
            for m in _UNCLEAR.finditer(line):
                yield mark("Unclear speech marker", m.start(), m.end())
            spans = list(units(line))
            words = [{"text": line[a:b], "reasons": [], "suggestions": []} for a, b in spans]
            if entries:
                _matches(words, entries)
            keys = [token(w["text"]) for w in words]
            until = 0
            for i, w in enumerate(words):
                for hint in w["suggestions"]:
                    yield mark(
                        "Glossary alias",
                        spans[i][0],
                        spans[i + hint["words"] - 1][1],
                        hint["text"],
                    )
                if i < until:
                    continue
                for size in range(min(6, (len(keys) - i) // 2), 0, -1):
                    if all(keys[i : i + size]) and keys[i : i + size] == keys[i + size : i + 2 * size]:
                        until = i + 2 * size
                        yield mark("Adjacent repetition", spans[i][0], spans[until - 1][1])
                        break

    items = list(islice(prompts(), limit + 1))
    return {"schema": 1, "mode": "untimed", "prompts": items[:limit], "truncated": len(items) > limit}
