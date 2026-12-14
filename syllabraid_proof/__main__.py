"""Review a timed transcript or get plain-text prompts, offline. Try --demo."""

from __future__ import annotations

import argparse
import json
import wave
from pathlib import Path

from . import __version__, analyze, inspect_text, plan
from .demo import GLOSSARY, lecture


def summary(data: dict) -> str:
    if "prompts" in data:
        rows = [f"Untimed text · {len(data['prompts'])} prompts"]
        for item in data["prompts"]:
            hint = f" (check {item['suggestion']})" if item["suggestion"] else ""
            rows.append(
                f"Line {item['line']}, column {item['column']} · {item['reason']}: {item['text']}{hint}"
            )
        if data["truncated"]:
            rows.append("More prompts available. Increase --limit.")
    else:
        result = data["plan"]
        quality = data["report"]["quality"]
        rows = [
            f"{len(result['queue'])} clips · {result['method']} · {result['listening_seconds']:.1f} s audio · {result['charged_seconds']:.1f}/{result['budget_seconds']:g} s charged",
            f"Fitted estimates for {quality['estimated_words']}/{quality['words']} words · {quality['approximate_times']} approximate times",
        ]
        if data.get("demo"):
            rows.insert(0, "Fictional lecture · illustrative times and confidence")
        for clip in result["queue"]:
            rows.append(f"{clip['start']:.1f}–{clip['end']:.1f} s  {clip['text']}")
            rows.append("  " + ", ".join(clip["reasons"]))
            for i in clip["indices"]:
                for hint in data["report"]["words"][i]["suggestions"]:
                    rows.append("  Check against " + hint["source"] + ": " + hint["text"])
        if not result["queue"]:
            rows.append("No passage fits. Check timing or increase --seconds.")
    return "\n".join(rows)


def run(args):
    glossary = (
        args.glossary.read_text(encoding="utf-8-sig")
        if args.glossary
        else GLOSSARY
        if args.demo
        else ""
    )
    fmt = args.format
    if args.demo:
        source = lecture()
    else:
        source = args.transcript.read_bytes()
        if fmt == "auto" and args.transcript.suffix.lower() in {".txt", ".jsonl"}:
            fmt = args.transcript.suffix.lower()[1:]
    if fmt == "txt":
        if (
            args.demo
            or args.audio
            or args.seconds is not None
            or args.duration is not None
            or args.alternative
            or args.switch_seconds
            or args.method != "auto"
            or args.importance
            or args.disagreement_bonus
        ):
            raise ValueError(
                "Untimed text supports --limit and --glossary. Supply timestamps to schedule listening."
            )
        return inspect_text(source.decode("utf-8-sig"), glossary=glossary, limit=args.limit)
    report = analyze(
        source,
        fmt=fmt,
        audio=args.audio,
        duration=args.duration,
        alternative=args.alternative.read_bytes() if args.alternative else None,
        estimate=not args.unfitted,
        language="en" if args.demo else args.language,
        glossary=glossary,
    )
    result = plan(
        report,
        args.seconds if args.seconds is not None else 4 if args.demo else 60,
        context=args.context,
        method=args.method,
        max_cells=args.max_cells,
        switch_seconds=args.switch_seconds,
        importance=args.importance,
        disagreement_bonus=args.disagreement_bonus,
    )
    return {"plan": result, "report": report, **({"demo": True} if args.demo else {})}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("transcript", type=Path, nargs="?")
    src.add_argument("--demo", action="store_true", help="Try a fictional lecture")
    p.add_argument(
        "--format", choices=["auto", "json", "jsonl", "srt", "vtt", "csv", "txt"], default="auto"
    )
    p.add_argument(
        "--seconds", type=float, help="Playback budget including switch costs (default 60, demo 4)"
    )
    p.add_argument(
        "--switch-seconds", type=float, default=0, help="Charge per started clip, rounded up to 0.1 s"
    )
    p.add_argument(
        "--max-cells",
        type=int,
        default=8000000,
        help="Exact table limit (default 8,000,000). Allow one traceback byte per cell plus working memory.",
    )
    p.add_argument("--audio", type=Path, help="Optional PCM16 WAV evidence")
    p.add_argument("--alternative", type=Path, help="A second timed transcript")
    p.add_argument("--glossary", type=Path, help="One canonical name | alias per line")
    p.add_argument("--duration", type=float)
    p.add_argument("--context", type=float, default=0.4)
    p.add_argument("--importance", type=float, default=0.0)
    p.add_argument("--disagreement-bonus", type=float, default=0.0)
    p.add_argument(
        "--method",
        choices=["auto", "exact", "greedy"],
        default="auto",
        help="Auto falls back to greedy above the cell limit. Exact maximizes estimated coverage and stops above the limit.",
    )
    p.add_argument(
        "--language", help="Declare the transcript language. Only en enables English estimates."
    )
    p.add_argument("--unfitted", action="store_true", help="Disable English risk estimates")
    p.add_argument("--limit", type=int, default=100, help="Maximum untimed prompts")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--summary", action="store_true", help="Print a readable queue")
    mode.add_argument(
        "--json", action="store_true", help="Print structured results (default except demo)"
    )
    p.add_argument("--output", type=Path, help="Create a new file without overwriting")
    args = p.parse_args()
    try:
        data = run(args)
        brief = args.summary or (args.demo and not args.json and not args.output)
        text = summary(data) if brief else json.dumps(data, allow_nan=False, indent=2)
        if args.output:
            with args.output.open("x", encoding="utf8") as f:
                f.write(text + "\n")
        else:
            print(text)
    except (ValueError, OSError, wave.Error, EOFError, RecursionError, OverflowError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
