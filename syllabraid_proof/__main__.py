"""Build a prioritized review queue from an existing timed transcript, entirely offline."""

import argparse
import json
import wave
from pathlib import Path

from . import analyze, plan


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("transcript", type=Path)
    p.add_argument("--seconds", type=float, required=True, help="Maximum unique audio in seconds")
    p.add_argument("--audio", type=Path, help="Optional PCM16 WAV")
    p.add_argument("--alternative", type=Path, help="A second timed transcript")
    p.add_argument("--glossary", type=Path, help="One canonical name | alias per line")
    p.add_argument("--duration", type=float)
    p.add_argument("--context", type=float, default=0.4)
    p.add_argument("--importance", type=float, default=0.0)
    p.add_argument("--disagreement-bonus", type=float, default=0.0)
    p.add_argument("--method", choices=["auto", "exact", "greedy"], default="auto")
    p.add_argument("--unfitted", action="store_true", help="Disable English risk estimates")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    try:
        report = analyze(
            args.transcript.read_bytes(),
            audio=args.audio,
            duration=args.duration,
            alternative=args.alternative.read_bytes() if args.alternative else None,
            estimate=not args.unfitted,
            glossary=args.glossary.read_text(encoding="utf-8-sig") if args.glossary else (),
        )
        result = plan(
            report,
            args.seconds,
            context=args.context,
            method=args.method,
            importance=args.importance,
            disagreement_bonus=args.disagreement_bonus,
        )
        data = json.dumps({"plan": result, "report": report}, allow_nan=False, indent=2)
        if args.output:
            with args.output.open("x", encoding="utf8") as f:
                f.write(data + "\n")
        else:
            print(data)
    except (ValueError, OSError, wave.Error, EOFError, RecursionError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
