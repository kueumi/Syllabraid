"""From the repository root, run python -m examples.proofread after installing either distribution."""

from pathlib import Path

from syllabraid_proof import analyze, plan


def from_faster_whisper(segments, duration):
    """Call with segments produced using word_timestamps=True."""
    rows = [
        {"text": w.word, "start": w.start, "end": w.end, "probability": w.probability}
        for s in segments
        for w in (s.words or [])
    ]
    return plan(analyze(rows, duration=duration), seconds=120)


def from_pipeline(response):
    """Pass the dict from a transformers ASR pipeline with return_timestamps='word'."""
    return plan(analyze(response), seconds=60)


if __name__ == "__main__":
    demo = Path(__file__).resolve().parents[1] / "syllabraid/web/proof.json"
    report = analyze(demo.read_bytes(), glossary=["Leighton's | Latins"])
    for item in plan(report, 10)["queue"]:
        print(f"{item['start']:6.1f}–{item['end']:.1f} s  {item['text']}")
