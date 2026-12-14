# Syllabraid Proof

**Try it now** with `python -m syllabraid_proof --demo` from a checkout or `syllabraid-proof --demo` after installing. The example is a fictional lecture with illustrative scores.

Turn a timed transcript into a listening queue. The library runs on Python 3.11+ with **zero runtime dependencies**. No ASR engine, GPU, connection or API key is needed. Estimates use a small local statistical profile.

Install the standalone wheel in a virtual environment, or use `python -m pip install ./syllabraid_proof` from the repository root. The main Syllabraid app now depends on this distribution. Use a fresh environment when upgrading from 0.3 to avoid stale overlapping files. The pre-release wheel installs with `python -m pip install syllabraid_proof-0.4.0rc1-py3-none-any.whl`.

**Quality option** · `syllabraid-proof talk.json --seconds 90 --method exact --max-cells 64000000 --summary` or `plan(report, 90, method="exact", max_cells=64_000_000)`. The default Auto switches to greedy above eight million active cells. Exact refuses over-limit work. Raising the limit permits more planning CPU and memory, about one byte per cell for traceback alone. Optimality applies to the estimated values on the grid.

## First queue

```python
from syllabraid_proof import Word, advance, analyze, plan, replan

words = [
    Word("Follow", 0.2, 0.7, 0.98),
    Word("the", 0.7, 0.9, 0.99),
    Word("gradiant", 0.9, 1.6, 0.35),
    Word("uphill", 5.5, 6.2, 0.68),
]
report = analyze(words, language="en", duration=7, glossary=["gradient | gradiant"])
result = plan(report, seconds=2, importance=1)
clip = result["queue"][0]
print(clip["start"], clip["end"], clip["text"])
print(report["words"][clip["focus"]]["suggestions"])
# Only after a human has listened and explicitly identified a wrong word
state = advance(report, {}, clip, corrected=2)
next_result = replan(report, seconds=4, state=state, importance=1)
```

The library neither plays audio nor modifies transcripts. Implement playback and confirmation in the host app. Return the original word array alongside edited display text to keep timings auditable. All reports, plans and states serialize to JSON.

```sh
syllabraid-proof captions.vtt --seconds 45
python -m syllabraid_proof words.json --audio lecture.wav --seconds 120 --output review.json
```

The output contains `report` and `plan`. Passing an existing output filename fails instead of overwriting data. Standard output includes transcript text. Redirect it to a private location. Use `--help` for terminology, alternative, salience and optimizer options.

## Import contract

* `parse(data, fmt="auto")` accepts a list of `Word(text, start, end, confidence=None)`, mapping rows, a JSON-compatible transcript object, or UTF-8 text or bytes. Strings are content. `load(path)` explicitly reads a file. `analyze` takes the same input as `parse`. Pass `fmt="json"`, `"csv"`, `"srt"` or `"vtt"` to override auto detection.
* The portable row shape is `{"word":"hello","start":0.2,"end":0.6,"confidence":0.8}`. Seconds are absolute. Confidence must be a finite probability-like value in [0, 1]. Omit unknown scores. Do not pass logits or sentence-level confidence as word probabilities.
* Supported shapes include Whisper or OpenAI-style `words`, nested `segments[].words`, WhisperX `word_segments`, Vosk `result`, Hugging Face `chunks[].timestamp`, first-alternative Google word times and first-channel Deepgram words. SDK response objects should first be converted to plain dictionaries. These are format adapters, without vendor network calls. Convert untimed rows or supply reliable timestamps first.
* CSV uses headers `start,end,word,confidence` with `text` also accepted. Subtitle cues and multiple words in a single row get evenly spaced **approximate** times. Use one chronological track at a time. Starts and ends must each be nondecreasing. Reject nested spans, missing times and invalid scores. Chinese and Japanese caption imports use approximate Han and kana character units with attached punctuation. Real timed words are kept. This fallback has no language-specific effectiveness evidence.
* `audio` optionally names a PCM16 WAV, mono or stereo, 4–192 kHz divisible by 50. The first channel supplies acoustic features. No audio is transmitted. Supply `duration` for trailing silence without WAV. Otherwise the duration defaults to the audio length or last word end.
* `alternative` accepts a second timed transcript on the same clock. A different reading within a ±0.6 s neighborhood can supply an unverified suggestion. No matching nearby word can signal an omission. `glossary` accepts lines of canonical terms and optional pipe-separated aliases. Suggestions are evidence to check, never applied automatically.

## Returned evidence

`report["quality"]` includes estimate coverage, total expected errors where available, profile name, scope and disagreement counts. Each word has its index, input row index, text, times, raw confidence, reasons, priority flag, suggestions and estimated probabilities for `emitted`, `substitution`, `insertion` and `deletion`. A deletion means one or more omitted reference words anchored here, usually before this word. It has no guaranteed acoustic location. Estimates are fitted on English audiobooks with Whisper Tiny and Parakeet. **Calibration may transfer poorly**, especially on other recognizers, languages or domains. Set `language="en"` or `--language en` for known English. An English language declaration in JSON is also accepted. Unlabelled, mixed or non-English drafts use heuristic ranking only. Inspect `quality.scoring`. Disable estimates with `estimate=False` or `--unfitted`. Missing confidence or approximate times yield null probabilities and a heuristic queue. Even without audio the text profile uses confidence and timestamps. These numbers cannot certify accuracy.

## Scheduling and state

`plan(report, seconds, context=0.4, method="auto", importance=0, disagreement_bonus=0)` returns clips in descending benefit per second with `start`, `end`, `indices`, `focus`, `text`, `reasons` and `benefit`. The budget caps the union of selected playback intervals on a 100 ms grid. It excludes seeking, reading, typing and replays. `illustrative_work_seconds` adds configurable `setup_seconds` per block and `correction_seconds` per expected error. Defaults of 1 and 4 are examples without human validation. This field is null if any selected probabilities are unavailable.

The exact dynamic program counts overlapping context once. Above `max_cells=8000000`, auto switches to greedy density selection. Explicit `method="exact"` raises for an oversized table. Raise the limit only when sufficient RAM and time are available. `method="greedy"` requests the fast approximation. The label `all` indicates all individually feasible positive positions fit together.

Set `importance=1` to double the value of priority positions (numbers, a fixed English vocabulary and glossary hits). `disagreement_bonus=1` gives the same extra weight to disagreements. These bonuses are additive, optional and independent of the reported probabilities. Use `advance(report, state, clip)` to charge the entire clip and exclude its covered positions. `skip=True` charges it as skipped. An explicitly corrected token index boosts future occurrences of the original normalized word. A cue edit alone provides no such feedback. Use `replan(report, total_seconds, state, ...)` after each action, passing the same scoring options. Save state only alongside the identical immutable report and never reuse it for a different transcript.

Source code is Apache-2.0. See NOTICE for the attribution of the fitted statistical profile.

## Choosing an input

| What you have | What you get |
|---|---|
| Original Whisper JSON with word probabilities | Word times, reasons, fitted estimates on eligible words |
| Whisper JSON segments, whisper.cpp JSON offsets in milliseconds, SRT or WebVTT | Cue text with approximate evenly spaced positions. No fitted probabilities |
| Timed JSON or CSV without confidence | Timed clips ranked by heuristics |
| A plain TXT file | Line, column and text prompts. No listening schedule |
| Optional local PCM16 WAV plus timed text | Acoustic features. For playback use the separate app or your own player |

For Whisper JSONL use the file extension with the CLI or `load`, or specify `fmt="jsonl"` for segment rows. A single timed JSON object, `start_time` and `end_time`, and `timestamp: [start, end]` are also accepted. `parse(..., max_words=200000)` can bound expansion into words. Use trusted inputs of reasonable size. Split tracks with nested times. The profile cannot distinguish a word-level score from a segment score supplied as a word field.

```sh
syllabraid-proof lecture.json --seconds 120 --switch-seconds 2 --summary
syllabraid-proof notes.txt --glossary terms.txt --limit 20 --summary
syllabraid-proof --demo --json
```

```python
from syllabraid_proof import inspect_text

for item in inspect_text("The the gradiant [unclear]", glossary="gradient | gradiant")["prompts"]:
    print(item["line"], item["column"], item["text"], item["reason"])
```

`inspect_text` flags repeated lines, adjacent repetitions of up to six tokens on one line, uncertainty markers and glossary aliases. Coordinates are one-based Unicode character positions with exclusive end columns. Results are prompts in line order, up to 100 by default. Check `truncated`. CLI defaults to JSON with a file. The interactive demo defaults to a short summary. Plain text has no meaningful time budget.

In `plan` and `replan`, `switch_seconds` reserves time for each clip start, including the first. It rounds up to a tenth of a second. Shorter gaps can be played through. `charged_seconds` includes these starts and `listening_seconds` measures playback alone. Default switch cost is zero. With a positive charge, that value replaces the optional setup assumption in the illustrative workload. Replays and manual editing are outside the budget. `advance` debits the charged amount.
