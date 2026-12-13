"""Render reviewed cues. Word-level evidence remains an immutable record of inference."""

from __future__ import annotations

import csv
import html
import io
import json

FORMATS = ("txt", "md", "json", "srt", "vtt", "csv")


def timestamp(t: float, sub: bool = False) -> str:
    seconds, ms = divmod(round(t * 1000), 1000)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02}{',' if sub else '.'}{ms:03}"


def cell(value: str) -> str:
    return (
        "'" + value
        if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\r", "\n", "\t"))
        else value
    )


def export(doc: dict, fmt: str) -> str:
    if fmt not in FORMATS:
        raise ValueError("Unknown format")
    if fmt == "json":
        return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    segments = [s for s in doc["segments"] if s["text"].strip()]
    if fmt == "csv":
        out = io.StringIO(newline="")
        writer = csv.writer(out)
        writer.writerow(["start", "end", "speaker", "text"])
        for s in segments:
            writer.writerow([s["start"], s["end"], s["speaker"] or "", cell(s["text"])])
        return out.getvalue()
    lines = []
    if fmt == "vtt":
        lines = ["WEBVTT", ""]
    if fmt == "md":
        lines = ["# Transcript" + (" (cleaned)" if doc["settings"]["clean"] else " (verbatim)"), ""]
    for i, s in enumerate(segments, 1):
        a = s["start"]
        b = max(a + 0.001, s["end"])
        line = ((s["speaker"] + ": ") if s["speaker"] else "") + s["text"]
        if fmt == "txt":
            lines.append(line)
        if fmt == "md":
            lines.extend([f"**{timestamp(a)}**  {html.escape(line)}", ""])
        if fmt in ("srt", "vtt"):
            sub = fmt == "srt"
            if sub:
                lines.append(str(i))
            lines.extend(
                [
                    f"{timestamp(a, sub)} --> {timestamp(b, sub)}",
                    html.escape(" ".join(line.splitlines())),
                    "",
                ]
            )
    return "\n".join(lines) + "\n"
