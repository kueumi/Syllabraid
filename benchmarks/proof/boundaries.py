"""Post hoc demo diagnostic. Hold the 10 s review queue fixed and vary ASR context and stitching."""

import json
import tempfile
import time
from pathlib import Path

from rapidfuzz.distance import Levenshtein

from syllabraid import audio, engine, models
from syllabraid_proof import analyze, plan

from ..metrics import errors, normalize


def guarded(draft, pred, q):
    # Accept only replacements bracketed by two aligned, time-compatible lexical anchors.
    left, right = q["indices"][0], q["indices"][-1]
    keys = [normalize(w["text"]) for w in draft]
    rival = [normalize(w["text"]) for w in pred]
    a, b = q["start"] - 2, q["end"] + 2
    window = [i for i, w in enumerate(draft) if a <= w["start"] < b]
    matches = []
    for op, i, j, k, _ in Levenshtein.opcodes([keys[i] for i in window], rival):
        if op == "equal":
            for ix in range(i, j):
                h, t = window[ix], k + ix - i
                if keys[h] and abs(draft[h]["start"] - pred[t]["start"]) < 0.75:
                    matches.append((h, t))
    before = [m for m in matches if m[0] < left]
    after = [m for m in matches if m[0] > right]
    if not before or not after:
        return None
    i, j = before[-1]
    k, l = after[0]
    return i + 1, k, pred[j + 1 : l]


def run():
    base = Path("syllabraid/web")
    ref = Path("examples/proof-reference.txt").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "demo.wav"
        audio.convert(base / "proof.flac", p)
        doc = analyze(engine.read(base / "proof.json"), language="en", audio=p)
        x = audio.samples(audio.pcm(p))
        del p
    draft = doc["words"]
    queue = sorted(plan(doc, 10)["queue"], key=lambda c: c["start"], reverse=True)
    model = models.load("parakeet", "cpu", "int8", 1)
    model.decode(x[:16000], "en", 1, "")

    def loss(ws):
        return errors(ref, " ".join(w["text"] for w in ws))["we"]

    def mid(w):
        return (w["start"] + w["end"]) / 2

    rows = []
    for pad in [1, 2]:
        naive = draft.copy()
        safe = draft.copy()
        elapsed = amount = accepted = 0
        details = []
        previous = len(draft)
        for q in queue:
            a, b = q["start"], q["end"]
            left, right = max(0, a - pad), min(doc["duration"], b + pad)
            amount += right - left
            start = time.process_time()
            result = model.decode(x[round(left * 16000) : round(right * 16000)], "en", 1, "")
            elapsed += time.process_time() - start
            pred = [
                {"text": w.text, "start": left + w.start, "end": left + w.end} for w in result.words
            ]
            old = [w for w in naive if a <= mid(w) < b]
            new = [w for w in pred if a <= mid(w) < b]
            naive = sorted([w for w in naive if not a <= mid(w) < b] + new, key=mid)
            change = guarded(draft, pred, q)
            ok = change is not None and change[1] <= previous
            if ok:
                i, j, chunk = change
                safe[i:j] = chunk
                previous = i
                accepted += 1
            details.append(
                {
                    "time": a,
                    "out": len(old),
                    "in": len(new),
                    "naive_delta": loss(naive) - loss(draft),
                    "guarded_delta": loss(safe) - loss(draft),
                    "guarded": ok,
                }
            )
        rows.append(
            {
                "pad": pad,
                "asr_seconds": round(amount, 2),
                "cpu": elapsed,
                "midpoint_edits": loss(naive),
                "anchored_edits": loss(safe),
                "accepted": accepted,
                "cumulative": details,
            }
        )
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
