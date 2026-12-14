"""Local transcript import. All times are seconds. No ASR runtimes are imported here."""

from __future__ import annotations

import csv
import html
import io
import json
import math
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float
    confidence: float | None = None


def _seconds(value: object) -> float:
    try:
        return _time_value(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(
            "Invalid or missing time. For untimed text use inspect_text or --format txt."
        ) from None


def _time_value(value: object) -> float:
    if isinstance(value, dict):
        if not {"seconds", "nanos"}.intersection(value):
            raise ValueError
        return float(value.get("seconds", 0)) + 1e-9 * int(value.get("nanos", 0))
    if isinstance(value, str):
        parts = value.strip().removesuffix("s").replace(",", ".").split(":")
        if len(parts) > 3:
            raise ValueError("Invalid time")
        total = 0.0
        for part in parts:
            total = total * 60 + float(part)
        return total
    if isinstance(value, bool):
        raise TypeError
    return float(value)


_CJK = re.compile(
    r"[\u3041-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff66-\uff9d\U00020000-\U000323af]"
)


def units(text: str, split_cjk: bool = True):
    """Yield character offsets. Keep marks and punctuation attached, never infer linguistic words."""
    for m in re.finditer(r"\S+", text):
        start = m.start()
        if split_cjk and _CJK.search(m[0]):
            previous = None
            for i in range(start, m.end()):
                ch = text[i]
                if unicodedata.category(ch)[0] in ("M", "P") or ch in "ﾞﾟ":
                    continue
                cjk = bool(_CJK.fullmatch(ch))
                if previous is not None and (cjk or previous):
                    yield start, i
                    start = i
                previous = cjk
        yield start, m.end()


def combine(words):
    return "".join(("" if w.get("join_left") else " ") + w["text"] for w in words).strip()


def _subtitles(text: str):
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        lines = block.strip().splitlines()
        if not lines or lines[0].startswith(("NOTE", "STYLE", "REGION")):
            continue
        for i, line in enumerate(lines):
            if "-->" in line:
                a, b = line.split("-->", 1)
                copy = html.unescape(re.sub(r"<[^>]*>", "", " ".join(lines[i + 1 :])))
                if copy.strip():
                    yield {"start": a.strip(), "end": b.strip().split()[0], "text": copy}
                break


def _extract(item: object) -> tuple[list, bool]:
    if isinstance(item, list):
        if any(isinstance(x, dict) and x.get("words") for x in item):
            return [
                w
                for seg in item
                for w in (
                    (seg.get("words") or [dict(seg, approximate=True)])
                    if isinstance(seg, dict)
                    else [seg]
                )
            ], False
        return item, False
    if not isinstance(item, dict):
        raise TypeError("Supply a list of words or a transcript object")
    if "results" in item and isinstance(item["results"], dict) and "channels" in item["results"]:
        return _extract(item["results"]["channels"][0]["alternatives"][0])
    if isinstance(item.get("results"), list):
        return [w for r in item["results"] for w in r["alternatives"][0]["words"]], False
    for key in ("words", "word_segments", "result"):
        if item.get(key):
            return item[key], False
    if item.get("segments"):
        segments = item["segments"]
        if any(s.get("words") for s in segments):
            return _extract(segments)
        return segments, True
    if "transcription" in item:
        # whisper.cpp offsets are milliseconds. Its tokens can be partial words.
        return [
            {
                "text": cue["text"],
                "start": _seconds(cue["offsets"]["from"]) / 1000,
                "end": _seconds(cue["offsets"]["to"]) / 1000,
            }
            for cue in item["transcription"]
        ], True
    if "chunks" in item:
        return item["chunks"], False
    if "words" in item or "segments" in item:
        return [], False
    if "text" in item or "word" in item:
        return [item], "word" not in item
    raise ValueError("Expected words, segments, chunks, or recognition results")


def parse(data: object, fmt: str = "auto", *, max_words: int | None = None) -> list[dict]:
    """Accept Word objects, JSON-compatible data, or UTF-8 JSON, CSV, SRT and WebVTT text."""
    fmt = fmt.lower().lstrip(".")
    if fmt not in {"auto", "json", "jsonl", "csv", "srt", "vtt"}:
        raise ValueError("Unsupported transcript format")
    if isinstance(data, bytes):
        data = data.decode("utf-8-sig")
    coarse = False
    language = None
    try:
        if isinstance(data, str):
            data = data.lstrip("\ufeff").strip()
            if fmt == "auto":
                fmt = "json" if data.startswith(("[", "{")) else "vtt" if "-->" in data else "csv"
            if fmt in ("srt", "vtt"):
                rows = list(_subtitles(data))
                coarse = True
                if not rows:
                    raise ValueError("No timed subtitle cues")
            elif fmt == "jsonl":
                records = [json.loads(line) for line in data.splitlines() if line.strip()]
                rows, coarse = _extract({"segments": records})
            elif fmt == "csv":
                rows = list(csv.DictReader(io.StringIO(data)))
                if not rows:
                    raise ValueError("Expected CSV rows with start, end and word or text")
            else:
                data = json.loads(data)
                rows, coarse = _extract(data)
        else:
            rows, coarse = _extract(list(data) if isinstance(data, tuple) else data)
        if isinstance(data, dict):
            language = data.get("language") or (data.get("settings") or {}).get("language")
            if data.get("audit"):
                langs = {row.get("language") for row in data["audit"]}
                if langs != {"en"}:
                    language = "und"
                elif not language:
                    language = "en"
        result = []
        for index, raw in enumerate(rows):
            obj = asdict(raw) if isinstance(raw, Word) else raw
            if not isinstance(obj, dict):
                raise TypeError(f"Invalid word {index}")
            text = obj.get("punctuated_word") or obj.get("word") or obj.get("text")
            if not isinstance(text, str) or not text.strip() or len(text) > 30000:
                raise ValueError(f"Invalid text at row {index}")
            if "timestamp" in obj:
                a, b = map(_seconds, obj["timestamp"])
            else:
                a = _seconds(obj.get("start", obj.get("startTime", obj.get("start_time"))))
                b = _seconds(obj.get("end", obj.get("endTime", obj.get("end_time"))))
            if not math.isfinite(a + b) or a < 0 or b < a or b > 1e9:
                raise ValueError(f"Invalid times at row {index}")
            if result and a + 1e-7 < result[-1]["start"]:
                raise ValueError(
                    "Use chronological non-overlapping tracks. Split overlapping captions first."
                )
            value = next(
                (
                    obj[k]
                    for k in ("confidence", "probability", "conf", "score")
                    if obj.get(k) not in (None, "")
                ),
                None,
            )
            if value is not None:
                try:
                    if isinstance(value, bool):
                        raise TypeError
                    value = float(value)
                except (TypeError, ValueError, OverflowError):
                    raise ValueError(f"Invalid confidence at row {index}") from None
                if not 0 <= value <= 1:
                    raise ValueError(f"Confidence outside [0, 1] at row {index}")
            # Preserve a provider's real word timestamps. Split only cue-like text.
            split = coarse or (
                "text" in obj
                and value is None
                and "word" not in obj
                and "source_index" not in obj
                and not isinstance(raw, Word)
            )
            parts = list(units(text, split))
            declared = obj.get("language") or language
            if language and language != "en":
                declared = language
            if max_words is not None and len(result) + len(parts) > max_words:
                raise ValueError("Transcript exceeds word limit")
            estimated = coarse or len(parts) > 1 or bool(obj.get("approximate"))
            for j, (left, right) in enumerate(parts):
                part = text[left:right]
                join_left = (left == parts[j - 1][1]) if j else obj.get("join_left")
                if join_left is None and result and not left and not coarse:
                    join_left = bool(_CJK.search(part) or _CJK.search(result[-1]["text"]))
                start = a + (b - a) * j / len(parts)
                end = a + (b - a) * (j + 1) / len(parts)
                if result and end + 1e-7 < result[-1]["end"]:
                    raise ValueError(
                        "Nested timing spans are unsupported. Import each speaker separately."
                    )
                result.append(
                    {
                        "text": part,
                        "start": start,
                        "end": end,
                        "confidence": value,
                        "approximate": estimated,
                        "source_index": index,
                        **({"language": declared} if isinstance(declared, str) else {}),
                        **({"join_left": bool(join_left)} if join_left is not None else {}),
                    }
                )
        return result
    except (TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError) as exc:
        raise ValueError("Expected text and finite start and end times on each word or cue") from exc


def load(path: str | Path, fmt: str = "auto") -> list[dict]:
    """Only this explicit path function reads transcript files. parse treats strings as text."""
    path = Path(path)
    if fmt == "auto" and path.suffix.lower() == ".jsonl":
        fmt = "jsonl"
    return parse(path.read_bytes(), fmt)
