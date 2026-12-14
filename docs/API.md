# Syllabraid for Python and command-line applications

## Independent proofreading in 0.4

See the [portable API and CLI](../syllabraid_proof/README.md). The full app depends on the separately installable module. Call `analyze(doc)` on the original result of `transcribe`, then `plan(report, seconds=120)` for a queue. These operations are local. The existing `doc["review"]` holds the original 0.2 whole-cue queue and remains separate.

Imported UI jobs may have null confidence, interpolated timings and `imported=true`. Optional `revision` and `proofreading` keys track concurrent changes and persistent progress. Word evidence is immutable. Corrections live in segment text. Never assume exported JSON represents a redacted transcript.

## Transcription

Use [language declarations](LANGUAGES.md) to restrict recognition or mark known English material for scoring. The JSON audit includes language_source (declared, detected, fixed or unknown). English cleanup is applied only for English windows throughout a recording. Check cleanup_requested and settings.clean for the requested and effective values.

Install the Python package from a checkout with `python -m pip install ./syllabraid_proof ".[parakeet,speakers]"`. Use Python 3.11–3.13. The package imports as `syllabraid`. No server is required.

## Offline Python interface

Run `syllabraid install tiny parakeet` once on a connected machine. Alternatively call `syllabraid.install("tiny")` and `syllabraid.install("parakeet")` explicitly. Copy the model directory into `$SYLLABRAID_HOME/models` on a disconnected machine if appropriate. The default is `~/.syllabraid/models`. Installation downloads weights separately under their own licenses.

```python
from pathlib import Path
from syllabraid import Settings, export, transcribe

options = Settings(
    mode="adaptive",
    threads=1,
    effort=0.75,
    reserve=0.0,
    review_seconds=90,
    glossary=["eigenvector | eigen vector", "linear transformation"],
)
result = transcribe(
    "lecture.m4a",
    options,
    progress=lambda fraction, stage: print(f"{fraction:.0%} {stage}"),
)
for item in result["review"]:
    cue = result["segments"][item["index"]]
    print(cue["start"], cue["text"], item["flags"])
Path("review.json").write_text(export(result, "json"), encoding="utf8")
Path("captions.vtt").write_text(export(result, "vtt"), encoding="utf8")
```

`transcribe(source, settings=None, *, adapters=None, reconcile=None, progress=None, cancelled=None) -> dict` runs synchronously. It accepts a local file path, creates a private temporary workspace, memory maps normalized audio and discards that workspace on return or handled failure. Source files and installed weights remain. No job history, uploads, implicit downloads or durable recovery in this interface. The caller owns any saved outputs. For long-running resumable workloads use the CLI.

* `Settings` validates options at construction. The default remains Accurate with Whisper Base. Use `Settings(mode="fast", model="parakeet")` for one CPU pass. Adaptive pins Tiny + Parakeet, CPU int8, English. Explicit incompatible settings are rejected. The hybrid mode requires a separate consent workflow in the app or CLI.
* `progress(fraction, message)` receives values between zero and one. Pass `cancelled=stop_event.is_set` to abort between chunks or cooperative processing stages. Catch `syllabraid.Cancelled`. Callbacks run in the caller's thread. An in-flight model operation can delay cancellation.
* Unknown options and invalid settings raise validation errors. A missing model raises `ValueError`. Filesystem, decoder and media errors propagate. Use a worker process for untrusted files. Run one job per worker and bound concurrency. Two recently used model instances can remain in process memory. Worker count multiplies memory use.
* `export(result, format)` returns a Unicode string. Formats are `txt`, `md`, `srt`, `vtt`, `csv` and `json`. Use lowercase names. CSV cells with formula prefixes are escaped.

## Replace a decoder or the local decision rule

See [the external decoder example](../examples/plugin.py) for a complete adapter. This works with local Fast, Accurate and Maximum Offline. Select an adapter with a name like `custom.lab` and pass `adapters={"custom.lab": my_decoder}`. Registered names are per call. Built-in names cannot be shadowed. No dynamic module loading, driver discovery, or persistent registration is needed. These are trusted Python callbacks and can access audio. Choose them accordingly.

A `Decoder` implements `decode(x, language, beam, terms) -> Hypothesis`. The array is mono 16 kHz float32, normalized to approximately ±1. Language can be absent. Beam is 1 or 5. Return `Hypothesis(source, words, language=None, runtime=None)` with sorted `Word(text, start, end, confidence, flags=[])` objects. Times are relative to the padded window in seconds. Preserve leading spaces on words where appropriate. Confidence must be finite between 0 and 1. There is no language model text cleanup in verbatim mode.

A `Reconciler` receives `(candidates, terms)` and returns `(selected_words, decisions)`. It must handle either one or two hypotheses after overlap filtering. Keep selections in chronological order within the clip. Return an empty decisions list or JSON-serializable audit entries. To select the primary verbatim use `reconcile=lambda candidates, terms: (candidates[0].words, [])`. Returning new words is the caller's responsibility. Adaptive uses the frozen model pair and rejects plugins. The self-contained [listening queue example](../examples/queue.py) takes a media path and writes WebVTT.

## Output contract

`schema_version="1.1"` extends the original JSON. The public surface is the names in [__init__.py](../syllabraid/__init__.py) and this document. Preserve existing names and field meanings within 0.2.x. Ignore unknown fields and optional diagnostics. Older jobs may have no schema version, routing, terminology or review fields. The browser can display those jobs. Internal model caches, training coefficients, temporary files and the local browser HTTP endpoints are implementation details.

| Field | Interpretation |
|---|---|
| `duration`, `settings` | Audio seconds and effective options, including private glossary and terminology |
| `segments[]` | `start`, `end`, `speaker`, `text`, `original`, inclusive `first` and `last` word indices, optional `edited` |
| `words[]` | Original emitted text, absolute times, raw `confidence`, warning `flags`, optional `speaker` and optional fitted `error_probability` |
| `audit[]` | Window offset and end in file time, language, candidates with **window-relative** times, disputed readings, cloud status, optional routing and risk |
| `audit[].routing` | Initial and final model, estimated CPU charges, predicted gain and actual decoder wall time. On retry, candidate zero is the retained expert |
| `audit[].risk` | Estimated probability of at least one window edit, expected edit count and recoverable count estimate. Values precede overlap cropping |
| `allocation` | Null outside Adaptive. Includes profile, configuration fingerprint, CPU quote, ceiling, rechecks, decoder wall seconds and decoder process CPU seconds |
| `review[]` | Priority order, zero-based cue `index`, start, estimated listening seconds, flags and a heuristic score. `calibrated` denotes availability of fitted word probabilities |
| `terminology[]` | Matched canonical term, original wording, whether an alias matched, inclusive word indices and file start time |
| `turns`, `reserved_usd` | Anonymous speaker spans and amount reserved for cloud verification. Python calls always reserve zero |

Single-model risk estimates are available with `Settings(mode="fast", model="tiny", device="cpu", precision="int8", language="en")` or the equivalent for Parakeet. Leave denoising off. This mode needs only the selected decoder. It records `audit[].risk` without a route. A custom reconciler, another language or an unprofiled runtime disables fitted Fast scores. When fitted probabilities are present, the listening queue ranks their sum per cue second. Raw warning marks remain separate.

In Adaptive, `decoder_seconds` and `decoder_cpu_seconds` sum the wall and process CPU measurements of selected calls, including model loads. Concurrent activity in the same process can contribute. Resumed jobs include measurements from completed chunks. CPU seconds are null when an old cache lacks measurements.

Edits change cue text. Word evidence, warnings, ranking and original terminology hits stay tied to the recognition result. Do not interpret original word times as a fresh alignment of edits. Word estimates cover emitted words only. A gap or empty window may hide missing speech. Never discard a recording solely on the basis of a confidence estimate.

## CLI

```sh
syllabraid models
syllabraid install tiny parakeet
syllabraid transcribe lecture.mp4 --mode adaptive --threads 1 --effort .75 --reserve 0 --review-seconds 120 --glossary examples/linear-algebra.txt --out notes --format json vtt txt
syllabraid transcribe part1.wav part2.mp3 --mode fast --model parakeet --out notes
syllabraid jobs
syllabraid resume JOB_ID --out notes --format json srt
syllabraid transcribe --help
```

Use `--config settings.json` for a JSON object of Settings fields. CLI flags override matching keys. Upload consent is never read from config. The default output is TXT plus JSON. Existing files get a job-ID suffix. Logs and progress go to stderr, output paths to stdout. An interrupted CLI job retains checkpoints. Resume with the same model revisions and settings. Paid jobs also need the operator enable flag, a private API key and renewed `--consent` as described in [Privacy](../PRIVACY.md). Keep credentials out of shell arguments and configuration files.

`--terms` supplies a short Whisper hotword prompt and matching preference in local pair reconciliation. It can influence the emitted transcript and is included in Hybrid context. Parakeet ignores that prompt. `--glossary` loads a UTF-8 review index of up to 500 lines, 180 characters per line, with aliases separated by `|`. It leaves the transcript untouched. Matching is case-insensitive on normalized emitted words. Mathematical notation often needs spoken aliases. Test ambiguous forms before relying on them. Glossary lines are not included as a separate cloud prompt.
