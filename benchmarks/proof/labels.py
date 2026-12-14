"""Reference-only edit accounting. No reference text enters the reusable library."""

from __future__ import annotations

from rapidfuzz.distance import Levenshtein

from syllabraid_proof.risk import important

from ..metrics import normalize


def sequence(words):
    tokens = []
    owners = []
    for i, w in enumerate(words):
        for t in normalize(w["text"]).split():
            tokens.append(t)
            owners.append(i)
    return tokens, owners


def labels(ref: list[str], words: list[dict], duration: float) -> list[dict]:
    hyp, owners = sequence(words)
    if not owners:
        raise ValueError("Cannot anchor reference edits in an empty transcript")
    result = [{"sub": 0, "ins": 0, "delete": 0, "salient": 0, "strict": 0} for _ in words]
    for op, i, j, k, l in Levenshtein.opcodes(ref, hyp):
        if op == "equal":
            continue
        for offset in range(max(j - i, l - k)):
            before = ref[i + offset] if i + offset < j else ""
            after = hyp[k + offset] if k + offset < l else ""
            idx = owners[min(k + offset if after else k, len(owners) - 1)]
            val = result[idx]
            val[{"replace": "sub", "delete": "delete", "insert": "ins"}[op]] += 1
            val["salient"] += int(important(before or after))
            # Conservative sensitivity: internal, alphabetic, non-filler 1:1 substitutions.
            val["strict"] += int(
                op == "replace"
                and 5 <= words[idx]["start"]
                and words[idx]["end"] <= duration - 5
                and all(
                    t.isalpha()
                    and len(t) > 1
                    and t
                    not in {
                        "um",
                        "uh",
                        "ah",
                        "hmm",
                        "inaudible",
                        "noise",
                        "unk",
                        "laughter",
                        "applause",
                    }
                    for t in (before, after)
                )
            )
    return result
