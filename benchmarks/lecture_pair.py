"""Independent full-window controls. Reuse identical decodes from the end-to-end lecture run."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

from syllabraid import Hypothesis, Settings, Word, adaptive, audio, engine, models, review, routing
from syllabraid.consensus import finish, mark

from .learn import labels
from .lecture import reference
from .metrics import errors


def score(ref: str, words: list[dict], options: Settings):
    segments = engine.cues(words, False)
    hyp = " ".join(s["text"] for s in segments)
    return errors(ref, hyp)


def listen(ref: str, words: list[dict], options: Settings, samples):
    review.anomalies(words, samples)
    review.terminology(words, options.glossary)
    segments = engine.cues(words, False)
    h = Hypothesis("adaptive", [Word(w["text"], w["start"], w["end"], w["confidence"]) for w in words])
    yy = labels(ref, h)
    out = {}
    for name in ("warning bonus", "raw", "released", "in order"):
        if name in ("warning bonus", "released"):
            queue = review.queue(
                words,
                segments,
                options.review_seconds,
                warning_bonus=True if name == "warning bonus" else None,
            )
        else:
            stripped = [
                {k: v for k, v in w.items() if k != "error_probability"} | {"flags": []} for w in words
            ]
            if name == "in order":
                queue = []
                rem = options.review_seconds
                for i, s in enumerate(segments):
                    t = max(0.25, s["end"] - s["start"])
                    if t > rem:
                        break
                    rem -= t
                    queue.append({"index": i, "seconds": t})
            else:
                queue = review.queue(stripped, segments, options.review_seconds)
        active = [segments[c["index"]] for c in queue]
        out[name] = {
            "seconds": sum(s["seconds"] for s in queue),
            "cues": len(queue),
            "reviewed_words": sum(c["last"] + 1 - c["first"] for c in active),
            "reviewed_errors": sum(sum(yy[c["first"] : c["last"] + 1]) for c in active),
        }
    return {"emitted_words": len(yy), "word_errors": sum(yy), "queues": out}


def compare(root: Path, work: Path):
    ref, a, b = reference(root / "mit.vtt")
    raw = audio.pcm(work / "lecture.wav")[round(a * audio.RATE) : round(b * audio.RATE)]
    windows = engine.read(work / "cache/windows.json")
    terms = Path("examples/linear-algebra.txt").read_text(encoding="utf8").splitlines()
    options = Settings(mode="adaptive", threads=1, glossary=terms)
    copy = work / "controls"
    copy.mkdir(exist_ok=True)
    all_words = {"tiny": [], "parakeet": [], "adaptive": []}
    picks = []
    for i in range(len(windows)):
        bounds = adaptive.clip_bounds(windows, i, len(raw))
        left, right, lo, hi = bounds
        for model in ["tiny", "parakeet"]:
            source = work / "cache" / f"decode-{i}-{model}.json"
            dest = copy / source.name
            if source.exists():
                h = adaptive.recover(engine.read(source)["candidate"])
                picks.append((i, model))
            elif dest.exists():
                h = adaptive.recover(engine.read(dest))
            else:
                h = models.decode(model, options, audio.samples(raw[left:right]), 1)
                mark(h, options.threshold)
                engine.save(dest, asdict(h))
            selected = [
                replace(w, start=w.start + left / audio.RATE, end=w.end + left / audio.RATE)
                for w in h.words
                if lo <= w.mid * audio.RATE + left < hi
            ]
            final = finish(selected, max(lo, left) / audio.RATE, min(hi, right) / audio.RATE)
            if source.exists():
                data = engine.read(source)["risk"]
            else:
                x = audio.samples(raw[left:right])
                data = routing.estimate(h, len(x) / audio.RATE, routing.acoustics(x), routing.profile())
            p = [
                v
                for w, v in zip(h.words, data["word_error"], strict=True)
                if lo <= w.mid * audio.RATE + left < hi
            ]
            for w, v in zip(final, p, strict=True):
                word = {**w, "error_probability": v, "flags": list(w["flags"])}
                if v >= 0.2:
                    word["flags"].append("estimated error risk")
                all_words[model].append(word)
                if source.exists():
                    all_words["adaptive"].append({**word, "flags": list(word["flags"])})
        if i % 10 == 0:
            print(i, len(windows), file=sys.stderr, flush=True)
    if [i for i, _ in picks] != list(range(len(windows))):
        raise ValueError("Run only after completing the default lecture trial")
    baseline = engine.read(work / "private.json")
    assert [(w["text"], w["start"], w["end"]) for w in all_words["adaptive"]] == [
        (w["text"], w["start"], w["end"]) for w in baseline["words"]
    ]
    return {
        "scores": {n: score(ref, words, options) for n, words in all_words.items()},
        "review": {n: listen(ref, words, options, raw) for n, words in all_words.items()},
    }


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
