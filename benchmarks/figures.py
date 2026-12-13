"""Self-contained SVGs. Generated directly from the numerical release records."""

from __future__ import annotations

import itertools
import math
from html import escape
from pathlib import Path

INK = "#172336"
MUTED = "#526179"
TEAL = "#007b65"
VIOLET = "#5947cc"
ORANGE = "#ae4a1c"
HAIR = "#e4e9ef"


def text(x, y, label, size=14, color=MUTED, weight=400, anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(label))}</text>'


def canvas(title, description):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="500" viewBox="0 0 960 500" role="img" aria-labelledby="title desc" font-family="system-ui, sans-serif">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
        '<rect width="960" height="500" fill="white" rx="14"/>',
        text(38, 44, title, 24, INK, 700),
        text(38, 73, description, 15),
    ]


def line(x, y, u, v, c=HAIR, w=1):
    return f'<path d="M{x:.1f} {y:.1f} L{u:.1f} {v:.1f}" stroke="{c}" stroke-width="{w}"/>'


def dot(x, y, c, r=6):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="white" stroke-width="1.8"/>'


def frontier(metrics):
    runs = metrics["main"]
    route = ["route0", "route25", "route50", "route75", "parakeet"]
    keys = route + ["tiny", "always_pair", "old_gate", "duration", "post"]
    cpu = {k: runs[k]["cpu_per_hour"] for k in keys}
    wer = {k: runs[k]["wer"] for k in keys}
    limit = 5 * math.ceil(max(wer.values()) / 5)
    low = 200 * math.floor((min(cpu.values()) - 50) / 200)
    high = 200 * math.ceil((max(cpu.values()) + 40) / 200)

    def xy(k):
        return (74 + 572 * (cpu[k] - low) / (high - low), 411 - 287 * wer[k] / limit)

    svg = canvas(
        "What does another CPU minute buy?",
        "1,000 LibriSpeech recordings  ·  Fixed decoder outputs  ·  Lower and farther left is better",
    )
    svg.append(text(74, 105, "Word error rate", 14, INK, 600))
    for tick in range(0, limit + 1, 5):
        y = 411 - 287 * tick / limit
        svg.extend([line(74, y, 646, y), text(61, y + 5, f"{tick}%", anchor="end")])
    for tick in range(low, high + 1, 200):
        x = 74 + 572 * (tick - low) / (high - low)
        svg.extend([line(x, 124, x, 411), text(x, 435, str(tick), anchor="middle")])
    svg.append(text(360, 473, "Decoder CPU seconds per audio hour", 14, INK, 600, "middle"))
    for a, b in itertools.pairwise(route):
        svg.append(line(*xy(a), *xy(b), TEAL, 3))
    for k in keys:
        c = TEAL if k in route[:-1] else VIOLET if k in {"tiny", "parakeet"} else ORANGE
        x, y = xy(k)
        svg.append(dot(x, y, c, 7 if k == "route75" else 6))
    svg.append(text(697, 115, "Policy", 13, INK, 600))
    svg.append(text(924, 115, "WER", 13, INK, 600, "end"))
    for i, (name, k, c) in enumerate(
        [
            ("Tiny", "tiny", VIOLET),
            ("Minimum", "route0", TEAL),
            ("Direct 25", "route25", TEAL),
            ("Direct 50", "route50", TEAL),
            ("Direct 75", "route75", TEAL),
            ("Parakeet", "parakeet", VIOLET),
            ("Duration 50", "duration", ORANGE),
            ("Reserve all", "post", ORANGE),
            ("Legacy trigger", "old_gate", ORANGE),
            ("Always pair", "always_pair", ORANGE),
        ]
    ):
        y = 145 + i * 30
        svg.extend(
            [
                dot(702, y - 5, c),
                text(718, y, name, 14, INK, 600 if k == "route75" else 400),
                text(924, y, f"{wer[k]:.2f}%", 14, c, 600, "end"),
            ]
        )
    svg.append("</svg>")
    return "\n".join(svg) + "\n"


def calibration(metrics):
    values = metrics["calibration"]["LibriSpeech"]
    svg = canvas(
        "Can the risk scores be trusted?",
        "Expected calibration error  ·  Ten equal-width bins on the frozen English test set  ·  Lower is better",
    )
    colors = {"fitted": TEAL, "raw": "#8291aa"}
    for i, (source, label) in enumerate(
        [("raw", "Raw uncertainty"), ("fitted", "Calibrated estimate")]
    ):
        svg.extend(
            [dot(53 + 230 * i, 108, colors[source]), text(68 + 230 * i, 113, label, 14, INK, 600)]
        )
    for i, level in enumerate(["word", "segment"]):
        x = 38 + i * 459
        svg.append(text(x, 162, ["Emitted word", "Decoded window"][i], 18, INK, 600))
        peak = max(100 * v["ece"] for k, v in values.items() if level in k)
        for j, (engine, name) in enumerate(
            [("tiny", "Tiny"), ("parakeet", "Parakeet"), ("route75", "Direct 75")]
        ):
            y = 195 + j * 95
            svg.append(text(x, y, name, 14, INK, 600))
            for diff, source in enumerate(colors):
                p = 100 * values[f"{engine}.{level}.{source}"]["ece"]
                w = 348 * p / max(peak, 0.01)
                yy = y + 10 + diff * 22
                svg.append(
                    f'<rect x="{x}" y="{yy}" height="14" width="{w:.1f}" rx="3" fill="{colors[source]}"/>'
                )
                svg.append(text(x + w + 8, yy + 12, f"{p:.2f}%", 13, INK, 600))
    svg.extend(
        [
            text(
                38,
                481,
                "Independent scales per panel. These measurements do not establish calibration on meetings or lectures.",
                13,
            ),
            "</svg>",
        ]
    )
    return "\n".join(svg) + "\n"


def draw(metrics, root: Path):
    for name, fn in (("cost", frontier), ("confidence", calibration)):
        (root / (name + ".svg")).write_text(fn(metrics), encoding="utf8")
