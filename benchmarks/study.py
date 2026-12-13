"""Aggregate numerical release records without audio, references, network or model installation."""

from __future__ import annotations

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

import numpy as np

from syllabraid.routing import Quote, plan

from .assess import reliability, series
from .listening import simulation

RESULTS = Path(__file__).with_name("results-v02")
DOCS = RESULTS.parents[1] / "docs"
ORDER = [
    "tiny",
    "route0",
    "route25",
    "route50",
    "route75",
    "parakeet",
    "duration",
    "hybrid_local",
    "post",
    "old_gate",
    "always_pair",
]
NAMES = dict(
    zip(
        ORDER,
        [
            "Tiny",
            "Minimum",
            "Direct 25",
            "Direct 50",
            "Direct 75",
            "Parakeet",
            "Duration 50",
            "Reserve half",
            "Reserve all",
            "Legacy trigger",
            "Always pair",
        ],
        strict=True,
    )
)
NAMES["turbo"] = "Large v3 Turbo"


def read(name: str, root: Path = RESULTS):
    path = root / (name + ".jsonl")
    with (
        path.open(encoding="utf8")
        if path.exists()
        else gzip.open(str(path) + ".gz", "rt", encoding="utf8")
    ) as fd:
        rows = [json.loads(line) for line in fd]
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError(f"Empty data or repeated identifiers in {name}")
    return rows


def summary(points):
    s = {k: sum(r[k] for r in points) for k in ("nw", "nc", "we", "ce", "duration", "cpu", "elapsed")}
    ts = np.array([p["elapsed"] for p in points])
    s.update(
        wer=100 * s["we"] / s["nw"],
        cer=100 * s["ce"] / s["nc"],
        util=100 * s["cpu"] / s["elapsed"],
        rtf=s["elapsed"] / s["duration"],
        cpu_per_hour=s["cpu"] * 3600 / s["duration"],
        p50=float(np.median(ts)),
        p95=float(np.quantile(ts, 0.95)),
        passes=sum(r.get("passes", 1) for r in points),
        n=len(points),
    )
    return s


def cluster_weights(rows, repeats=10000):
    """Stratify by source split. Keep every utterance of a sampled speaker."""
    groups = sorted({(r["split"], r["speaker"]) for r in rows})
    index = {k: i for i, k in enumerate(groups)}
    counts = Counter(source for source, _ in groups)
    rng = np.random.default_rng(20261213)
    weights = np.hstack(
        [rng.multinomial(n, np.full(n, 1 / n), size=repeats) for _, n in sorted(counts.items())]
    ).astype(float)
    owners = np.array([index[r["split"], r["speaker"]] for r in rows])
    return weights, owners


def paired(a, b, bootstrap):
    """Estimate differences with one shared draw per replicate and frozen route choices."""
    weights, owners = bootstrap
    if [(r["id"], r["nw"]) for r in a] != [(r["id"], r["nw"]) for r in b]:
        raise ValueError("Pair recordings with the same references")

    def clustered(points, field):
        return np.bincount(owners, weights=[r[field] for r in points], minlength=weights.shape[1])

    nw = clustered(a, "nw")
    dw = clustered(a, "we") - clustered(b, "we")
    dc = clustered(a, "cpu") - clustered(b, "cpu")
    bc = clustered(b, "cpu")
    ratios = {}
    for name, num, den in (("wer", dw, nw), ("cpu", dc, bc)):
        ci = np.quantile(100 * (weights @ num) / (weights @ den), [0.025, 0.975])
        ratios[name] = [float(100 * num.sum() / den.sum()), *ci.tolist()]
    return ratios


def groups(rows):
    yield "Full", rows
    for split in ["test-clean", "test-other"]:
        group = [r for r in rows if r["split"] == split]
        for snr in (None, 15, 5):
            yield (
                f"{split} · {str(snr) + ' dB' if snr else 'natural'}",
                [r for r in group if r["snr"] == snr],
            )


def schedules(rows):
    replay = {name: series(rows, name) for name in ORDER}
    for size in [1, 8, 32]:
        subset = []
        for i in range(0, len(rows), size):
            group = rows[i : i + size]
            quotes = [Quote(r["duration"], *r["predicted"]) for r in group]
            names = plan(quotes, 0.75)[0]
            subset.extend(dict(r, picks={"size": name}) for r, name in zip(group, names, strict=True))
        replay[f"block{size}"] = series(subset, "size")
    return replay


def budget(rows, method):
    counts = Counter(r["picks"][method] for r in rows)
    paid = sum(
        a + b
        if r["picks"][method] in ("pair", "both")
        else b
        if r["picks"][method] == "parakeet"
        else a
        for r in rows
        for a, b, _ in [r["predicted"]]
    )
    return paid, counts["parakeet"] + counts["both"] + counts["pair"], counts["both"] + counts["pair"]


def table(headers, rows):
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "|---" + "|---:" * (len(headers) - 1) + "|",
            *["| " + " | ".join(map(str, line)) + " |" for line in rows],
        ]
    )


def resource_table(measures):
    return table(
        [
            "Policy",
            "Edits",
            "WER %",
            "CER %",
            "Passes",
            "CPU s",
            "Wall s",
            "RTF",
            "CPU %",
            "p50 s",
            "p95 s",
        ],
        [
            [
                NAMES.get(name, name),
                s["we"],
                f"{s['wer']:.2f}",
                f"{s['cer']:.2f}",
                s["passes"],
                f"{s['cpu']:.1f}",
                f"{s['elapsed']:.1f}",
                f"{s['rtf']:.3f}",
                f"{s['util']:.1f}",
                f"{s['p50']:.2f}",
                f"{s['p95']:.2f}",
            ]
            for name, s in measures.items()
        ],
    )


def calibration(rows):
    return {
        f"{model}.{level}.{source}": reliability(rows, model, level, source == "raw")
        for model in ("tiny", "parakeet", "route75")
        for level in ("word", "segment")
        for source in ("raw", "fitted")
    }


def confidence_table(values):
    return table(
        [
            "Model · unit · score",
            "Errors / n",
            "Flagged",
            "ECE %",
            "Brier",
            "Precision %",
            "Recall %",
            "Top 10% recall",
        ],
        [
            [
                k.replace(".", " · "),
                f"{v['errors']} / {v['n']}",
                v["flagged"],
                f"{v['ece'] * 100:.2f}",
                f"{v['brier']:.4f}",
                f"{v['precision'] * 100:.1f}",
                f"{v['recall'] * 100:.1f}",
                f"{v['top10'] * 100:.1f}%",
            ]
            for k, v in values.items()
        ],
    )


def analyze(test, cal, turbo, ami, calls, languages):
    bootstrap = cluster_weights(test)
    datasets = {"LibriSpeech": test, "Calibration": cal, "AMI": ami, "Earnings-22": calls}
    runs = schedules(test)
    measures = {k: summary(v) for k, v in runs.items()}
    intervals = {}
    for a, b in [
        ("route75", "parakeet"),
        ("route75", "tiny"),
        ("route75", "always_pair"),
        ("route75", "old_gate"),
        ("route50", "duration"),
        ("route50", "post"),
        ("route50", "hybrid_local"),
        ("route50", "parakeet"),
        ("always_pair", "parakeet"),
        ("old_gate", "parakeet"),
        ("route0", "tiny"),
    ]:
        intervals[f"{NAMES[a]} − {NAMES[b]}"] = paired(runs[a], runs[b], bootstrap)
    values = {k: calibration(v) for k, v in datasets.items()}
    sections = [
        "# CPU study · generated measurements",
        "[Design, caveats and reproduction](STUDY.md) · [Interpretation](RESULTS-02.md)",
        "## Frozen English test panel",
        f"{len(test):,} recordings, {len({r['speaker'] for r in test})} speakers, {measures['tiny']['nw']:,} words, {measures['tiny']['duration'] / 3600:.3f} hours. Peak sampled worker RSS with both models resident was {max(r['peak'] for r in test) / 2**20:.0f} MiB. No GPU or API calls. Lower WER, CER and RTF are better.",
        resource_table({k: measures[k] for k in ORDER}),
        "CPU and wall seconds sum measured warm decodes. Latency quantiles use seconds per recording. CPU % is relative to one logical core. Workers ran concurrently under a four-core quota. Replay excludes installation, segmentation, feature extraction, reconciliation and queue time. See the full-pipeline lecture trial separately.",
        "## Paired changes",
        "WER in percentage points and relative CPU time in percent. Negative means lower. Brackets give paired 95% speaker bootstrap intervals conditional on the realized allocation. Only Direct 75 was designated as the primary operating point. Secondary comparisons are exploratory.",
        table(
            ["Comparison", "Δ WER (pp)", "Δ CPU (%)"],
            [
                [k, *[f"{diff:+.2f} [{lo:+.2f}, {hi:+.2f}]" for diff, lo, hi in v.values()]]
                for k, v in intervals.items()
            ],
        ),
        "## Routing and budgets",
    ]
    points = []
    for name in ORDER:
        spent, used, retries = budget(test, name)
        s = measures[name]
        cpu_delta = s["cpu"] - measures["tiny"]["cpu"]
        avoided = measures["tiny"]["we"] - s["we"]
        points.append(
            [
                NAMES[name],
                used,
                retries,
                f"{spent:.1f}",
                f"{s['cpu_per_hour']:.0f}",
                avoided,
                f"{avoided * 100 / cpu_delta:.1f}" if cpu_delta > 0 else "—",
            ]
        )
    sections.extend(
        [
            table(
                [
                    "Policy",
                    "Expert passes",
                    "Retries",
                    "Quoted CPU s",
                    "CPU s/audio h",
                    "Edits saved vs Tiny",
                    "Edits saved/100 extra CPU s",
                ],
                points,
            ),
            "For indivisible windows a small job can leave most upgrades unaffordable. Below, Direct 75 allocates within successive blocks of the frozen manifest. No recording is split.",
            resource_table(
                {
                    **{f"{n} window(s)": measures[f"block{n}"] for n in (1, 8, 32)},
                    "Full cohort": measures["route75"],
                }
            ),
            "## Acoustic conditions",
            table(
                [
                    "Source · added noise",
                    "n",
                    "Words",
                    "Tiny WER",
                    "Parakeet WER",
                    "Direct 50 WER",
                    "Direct 75 WER",
                    "Pair WER",
                ],
                [
                    [
                        label,
                        len(group),
                        sum(r["nw"] for r in group),
                        *[
                            f"{summary(series(group, m))['wer']:.2f}%"
                            for m in ("tiny", "parakeet", "route50", "route75", "always_pair")
                        ],
                    ]
                    for label, group in groups(test)
                ],
            ),
            "## Error detection and calibration",
            "Scores predict **error**, with a flag at 0.20. ECE uses ten equal-width bins. Lower ECE and Brier are better. The last column counts the share of errors among the highest-risk tenth of outputs. No deletion label can be attached to an absent word. These flags differ from the combined warning marks in the editor.",
            confidence_table(values["LibriSpeech"]),
        ]
    )
    listen = {name: simulation(test, name) for name in ("tiny", "parakeet", "route75")}
    sections.extend(
        [
            "## Listening simulation",
            "Spend at most 10% of test audio duration. Each clip is a single indivisible listening item. A uniform random sample of clips would cover about 10% of edits in expectation at 10% expected time. Oracle uses the true edit count for greedy allocation and is unavailable in production. These are opportunities to find errors, not observed human corrections. The editor ranks shorter cues and keeps separate warning marks.",
            table(
                ["Model", "Ranking", "Clips", "Audio s", "All edit recall", "Emitted error recall"],
                [
                    [
                        NAMES[m],
                        name,
                        d["n"],
                        round(d["seconds"], 1),
                        f"{d['edit_recall'] * 100:.1f}%",
                        f"{d['emitted_recall'] * 100:.1f}%",
                    ]
                    for m, group in listen.items()
                    for name, d in group.items()
                ],
            ),
        ]
    )
    matched = {r["id"]: r for r in test}
    subset = [matched[r["id"]] for r in turbo]
    if not all(
        x["nw"] == y["nw"] and x["duration"] == y["duration"]
        for x, y in zip(turbo, subset, strict=True)
    ):
        raise ValueError("Turbo panel mismatch")
    small = {m: summary(series(subset, m)) for m in ("tiny", "parakeet", "route75", "always_pair")}
    small["turbo"] = summary(turbo)
    sections.extend(
        [
            "## Turbo subset",
            f"{len(subset)} recordings, {small['turbo']['nw']} words. Three clips per source/noise condition. Routing uses decisions from the full panel. A separate Turbo worker peaked at {max(r['peak'] for r in turbo) / 2**20:.0f} MiB. Sample size and host contention preclude a general ranking.",
            resource_table(small),
        ]
    )
    for label in ("Calibration", "AMI", "Earnings-22"):
        rows = datasets[label]
        sections.extend(
            [
                f"## {label}",
                f"{len(rows)} clips · {sum(r['nw'] for r in rows)} words · {sum(r['duration'] for r in rows):.1f} seconds.",
                resource_table({k: summary(series(rows, k)) for k in ORDER}),
                confidence_table(values[label]),
            ]
        )
    for lang in ("fr", "es"):
        subset = [
            {**r, "speaker": "", "snr": None, "split": "FLEURS"}
            for r in languages
            if r["language"] == lang
        ]
        sections.extend(
            [
                f"## FLEURS · {lang}",
                f"{len(subset)} previously unused test recordings. The English router is disabled. Language supplied to Whisper.",
                resource_table(
                    {m: summary(series(subset, m)) for m in ("tiny", "parakeet", "always_pair")}
                ),
            ]
        )
    return "\n\n".join(sections) + "\n", {
        "main": measures,
        "listening": listen,
        "paired": intervals,
        "calibration": values,
        "turbo": small,
    }


def main():
    from .figures import draw

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "run", type=Path, nargs="?", help="Run directory. Omit to rebuild the checked-in report."
    )
    a = p.parse_args()
    if a.run:
        docs = metrics_dir = a.run / "report"
        docs.mkdir(parents=True, exist_ok=True)
        data = [
            read(name, a.run) for name in ("test", "cal", "turbo-scores", "ami", "calls", "languages")
        ]
    else:
        docs, metrics_dir = DOCS, RESULTS
        data = [read(name) for name in ("panel", "cal", "turbo", "ami", "calls", "languages")]
    test, cal, _, _, _, _ = data
    if len(test) != 1000 or len(cal) != 160:
        raise ValueError("Expected all 1000 test and 160 calibration rows")
    for k in ("speaker", "id"):
        if {r[k] for r in test} & {r[k] for r in cal}:
            raise ValueError("Calibration leakage")
    if list(map(len, data[2:])) != [18, 22, 24, 60]:
        raise ValueError("Incomplete transfer data")
    text, metrics = analyze(*data)
    if a.run:
        text = text.replace("(STUDY.md)", "(../../docs/STUDY.md)").replace(
            "(RESULTS-02.md)", "(../../docs/RESULTS-02.md)"
        )
    (docs / "TABLES.md").write_text(text, encoding="utf8")
    (metrics_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    draw(metrics, docs)


if __name__ == "__main__":
    main()
