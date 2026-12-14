"""Regenerate all 0.3 tables and the comparison figure from numerical evidence only."""

from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

DEFAULT = Path("benchmarks/results-v03")
BUDGETS = ["1", "2", "5", "10", "20"]
NAMES = {
    "chronological": "Chronological",
    "random": "Random ×10",
    "lowest": "Lowest confidence",
    "native_cues": "Raw cue risk",
    "disagreement": "Disagreement",
    "v02": "0.2 common context",
    "greedy": "Fitted greedy",
    "raw_dp": "Raw exact",
    "emitted": "Emitted only",
    "text": "No audio",
    "salience": "Priority terms ×2",
    "dual": "Disputed ×2",
    "proposed": "0.3 exact",
    "oracle": "Oracle",
    "original": "0.2 original†",
}


def ratio(a, b):
    return a / b if b else float("nan")


def ci(value):
    return [float(x) for x in np.percentile(value, [2.5, 97.5])]


def cluster_weights(rows):
    clusters = sorted({r["cluster"] for r in rows})
    matrix = np.array([[r["cluster"] == c for r in rows] for c in clusters], float)
    rng = np.random.default_rng(31003)
    draws = rng.multinomial(len(clusters), np.ones(len(clusters)) / len(clusters), size=10000)
    counts = draws @ matrix
    return counts / counts.sum(axis=1, keepdims=True)


def summarize(rows, pct):
    paths = [r["budgets"][pct] for r in rows]
    boot = cluster_weights(rows)
    ref = sum(r["ref"] for r in rows)
    total = sum(r["total"]["found"] for r in rows)
    proposed = np.array(
        [ratio(d["proposed"]["found"], r["total"]["found"]) for r, d in zip(rows, paths, strict=True)]
    )
    stats = {}
    for key in NAMES:
        data = [d[key] for d in paths]

        def coverage(*fields, data=data):
            return 100 * ratio(
                sum(sum(v[f] for f in fields) for v in data),
                sum(sum(r["total"][f] for f in fields) for r in rows),
            )

        recall = np.array(
            [ratio(v["found"], r["total"]["found"]) for r, v in zip(rows, data, strict=True)]
        )
        if not np.isfinite(recall).all():
            raise ValueError("Undefined recall in paired study")
        found = sum(v["found"] for v in data)
        shift = 100 * (proposed - recall)
        stats[key] = {
            "found": found,
            "recall": 100 * recall.mean(),
            "ci": ci(boot @ (100 * recall)),
            "delta": shift.mean(),
            "delta_ci": ci(boot @ shift),
            "precision": 100 * ratio(sum(v["hits"] for v in data), sum(v["n"] for v in data)),
            "remaining": 100 * ratio(total - found, ref),
            "micro": coverage("found"),
            "important": coverage("salient"),
            "strict": coverage("strict"),
            "emitted": coverage("sub", "ins"),
            "deletion": coverage("delete"),
            "seconds": sum(v["ticks"] for v in data) / 10,
        }
    return stats


def chart(stats, dest):
    colors = [
        ("oracle", "#586479"),
        ("proposed", "#007467"),
        ("greedy", "#983b16"),
        ("v02", "#653dae"),
        ("lowest", "#195692"),
        ("chronological", "#4f5969"),
    ]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="480" viewBox="0 0 900 480" role="img" aria-labelledby="t d">',
        '<title id="t">Reference edit recall at five playback budgets</title>',
        '<desc id="d">Average over 50 sources and two English recognizers. Values in PROOF-TABLES.md.</desc>',
        '<rect width="900" height="480" rx="14" fill="#f8fafc"/>',
        '<g font-family="system-ui, sans-serif" fill="#193447" font-size="15">',
        '<text x="40" y="42" font-size="23" font-weight="650">How many reference edits fall within the queue?</text>',
        '<text x="40" y="71">50 long-form sources · Two recognizers · Simulated review</text>',
    ]

    def x(p):
        return 84 + int(p) * 28

    def y(v):
        return 400 - 2.95 * v

    for t in range(0, 101, 20):
        out.append(
            f'<path d="M84 {y(t)}H650" stroke="#d5dee5"/><text x="70" y="{y(t) + 5}" text-anchor="end">{t}%</text>'
        )
    for p in BUDGETS:
        out.append(f'<text x="{x(p)}" y="427" text-anchor="middle">{p}%</text>')
    for i, (k, color) in enumerate(colors):
        points = [(x(p), y(stats[p][k]["recall"])) for p in BUDGETS]
        coords = " ".join(f"{a},{b:.2f}" for a, b in points)
        dash = 'stroke-dasharray="7 5"' if i in (0, 5) else ""
        out.append(
            f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{4 if i == 1 else 2}" {dash}/>'
        )
        for a, b in points:
            out.append(f'<circle cx="{a}" cy="{b:.2f}" r="3.5" fill="{color}"/>')
        out.append(
            f'<rect x="675" y="{135 + i * 39}" width="16" height="5" fill="{color}"/><text x="702" y="{142 + i * 39}">{NAMES[k]}</text>'
        )
    out.append(
        '<text x="360" y="460" text-anchor="middle">Share of audio duration allocated to playback</text></g></svg>'
    )
    dest.write_text("\n".join(out) + "\n", encoding="utf8")


def interval(m, key):
    lo, hi = m[key]
    return f"{lo:.2f} to {hi:.2f}"


def build(rows, dest):
    if len(rows) != 100 or len({r["id"] for r in rows}) != 50:
        raise ValueError("Incomplete evidence")
    for uid in {r["id"] for r in rows}:
        if {r["model"] for r in rows if r["id"] == uid} != {"tiny", "parakeet"}:
            raise ValueError("Unpaired models")
    stats = {}
    intro = [
        "# Playback simulation · all results",
        "",
        "Generated by `python -m benchmarks.proof.report` from [per-source records](../benchmarks/results-v03/records.jsonl.gz). See [study design](PROTOCOL-03.md) and [reproduction](PROOF-STUDY.md).",
        "",
        "![Reference edit recall by playback budget](review.svg)",
        "",
        "Each source contributes equally to mean recall. Both models receive equal weight. Intervals resample complete source groups. Δ is 0.3 exact minus the row in percentage points, paired within source. Only the combined 5% comparison with 0.2 common context is primary. Other rows are exploratory.",
        "",
        "Edits count distinct aligned events within each transcript. Combined counts sum two decodes per source. Random counts average ten orders. Time sums seconds of selected playback. Micro recall, precision over anchors, residual WER, priority recall, emitted recall, deletion recall and strict substitution recall pool counts. Rates are percentages. WER* assumes every covered edit disappears. † Original 0.2 uses unpadded cues and is outside the shared-context comparison. No human edits were measured.",
        "",
    ]
    lines = []
    for group, label in [
        ("both", "Both recognizers"),
        ("tiny", "Whisper Tiny"),
        ("parakeet", "Parakeet v3"),
    ]:
        selected = [r for r in rows if group == "both" or r["model"] == group]
        stats[group] = {}
        total = sum(r["total"]["found"] for r in selected)
        ref = sum(r["ref"] for r in selected)
        lines.extend(
            [
                f"## {label}",
                "",
                f"{ref:,} reference words · {total:,} edits · {100 * total / ref:.2f}% starting WER",
                "",
            ]
        )
        for pct in BUDGETS:
            m = summarize(selected, pct)
            stats[group][pct] = m
            lines.extend(
                [
                    f"### {pct}% playback",
                    "",
                    "| Schedule | Edits | Mean recall [95% CI] | Δ [95% CI] | Micro | Precision | WER* | Priority | Emitted | Deletions | Strict | Time |",
                    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for key, v in m.items():
                lines.append(
                    f"| {NAMES[key]} | {v['found']:.1f} | {v['recall']:.2f} [{interval(v, 'ci')}] | {v['delta']:+.2f} [{interval(v, 'delta_ci')}] | "
                    + " | ".join(
                        f"{v[k]:.2f}"
                        for k in [
                            "micro",
                            "precision",
                            "remaining",
                            "important",
                            "emitted",
                            "deletion",
                            "strict",
                            "seconds",
                        ]
                    )
                    + " |"
                )
            lines.append("")
    intro.extend(
        [
            "## Paired 5% results by source",
            "",
            "| Group | Recordings | Clusters | 0.3 recall | 0.2 recall | Δ [95% CI] |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for g in [
        "all",
        "course",
        "podcast",
        "talk",
        "call",
        "10 dB",
        "Original audio",
        "Timed or complete",
        "Shared prefix",
    ]:
        subset = [
            r
            for r in rows
            if g
            in {
                "all",
                r["category"],
                "10 dB" if r["snr"] else "Original audio",
                "Timed or complete" if r["bounded"] else "Shared prefix",
            }
        ]
        m = summarize(subset, "5")
        intro.append(
            f"| {g} | {len(subset) // 2} | {len({r['cluster'] for r in subset})} | {m['proposed']['recall']:.2f} | {m['v02']['recall']:.2f} | {m['v02']['delta']:+.2f} [{interval(m['v02'], 'delta_ci')}] |"
        )
    intro.extend(
        [
            "",
            "Small groups share instructors or shows. Group intervals can be unstable. Added noise is between sources.",
            "",
            "## Probability calibration",
            "",
            "Brier loss and ten-bin expected calibration error (ECE, percentage points). Native estimates are one minus the decoder score. Estimates can shift on new domains.",
            "",
            "| Recognizer | Event | Anchors | Predicted % | Observed % | Brier | ECE |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for model in ["tiny", "parakeet"]:
        for name in rows[0]["bins"]:
            arr = np.sum([r["bins"][name] for r in rows if r["model"] == model], axis=0)
            n, p, y, se = arr.sum(axis=0)
            intro.append(
                f"| {model} | {name} | {n:.0f} | {p * 100 / n:.2f} | {y * 100 / n:.2f} | {se / n:.4f} | {100 * np.abs(arr[:, 1] - arr[:, 2]).sum() / n:.2f} |"
            )
    intro.extend(
        [
            "",
            "## Process CPU per transcript",
            "",
            "Includes feature extraction from supplied words and optional PCM WAV, followed by a separate queue call. Disk cache and load can affect timing. ASR time includes preprocessing of prepared audio, inference and checkpoints. Paired recognizers ran as separate jobs.",
            "",
            "| Operation | Median ms | P95 ms | Total CPU s |",
            "|---|---:|---:|---:|",
        ]
    )
    for action in [
        "asr_cpu",
        "text",
        "features",
        *[p + "-" + k for p in BUDGETS for k in ["greedy", "proposed"]],
    ]:
        a = np.array([r["time"][action] for r in rows])
        intro.append(
            f"| {action} | {np.median(a) * 1000:.2f} | {np.percentile(a, 95) * 1000:.2f} | {a.sum():.3f} |"
        )
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "PROOF-TABLES.md").write_text(
        "\n".join(intro + [""] + lines).strip() + "\n", encoding="utf8"
    )
    chart(stats["both"], dest / "review.svg")
    return stats


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=Path, default=DEFAULT / "records.jsonl.gz")
    p.add_argument("--out", type=Path, default=Path("docs"))
    a = p.parse_args()
    with gzip.open(a.records, "rt", encoding="utf8") as f:
        build([json.loads(line) for line in f], a.out)
