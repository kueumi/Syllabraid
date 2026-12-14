# Syllabraid Proof

Turn a timed transcript into a listening queue. The library runs on Python 3.11+ with **zero runtime dependencies**. No ASR engine, GPU, connection or API key is needed. Estimates use a small local statistical profile.

Install the standalone wheel in a virtual environment, or use `python -m pip install ./syllabraid_proof` from the repository root. The main Syllabraid package already includes the same import path and console command. Use one distribution per environment to avoid overlapping files.

## First queue

```python
from syllabraid_proof import Word, advance, analyze, plan, replan

words = [
    Word("Follow", 0.2, 0.7, 0.98),
    Word("the", 0.7, 0.9, 0.99),
    Word("gradiant", 0.9, 1.6, 0.35),
    Word("uphill", 5.5, 6.2, 0.68),
]
report = analyze(words, duration=7, glossary=["gradient | gradiant"])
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
* CSV uses headers `start,end,word,confidence` with `text` also accepted. Subtitle cues and multiple words in a single row get evenly spaced **approximate** times. Use one chronological track at a time. Starts and ends must each be nondecreasing. Reject nested spans, missing times and invalid scores. English and whitespace-separated scripts work best. A character-based alignment for unsegmented scripts is outside this version.
* `audio` optionally names a PCM16 WAV, mono or stereo, 4–192 kHz divisible by 50. The first channel supplies acoustic features. No audio is transmitted. Supply `duration` for trailing silence without WAV. Otherwise the duration defaults to the audio length or last word end.
* `alternative` accepts a second timed transcript on the same clock. A different reading within a ±0.6 s neighborhood can supply an unverified suggestion. No matching nearby word can signal an omission. `glossary` accepts lines of canonical terms and optional pipe-separated aliases. Suggestions are evidence to check, never applied automatically.

## Returned evidence

`report["quality"]` includes estimate coverage, total expected errors where available, profile name, scope and disagreement counts. Each word has its index, input row index, text, times, raw confidence, reasons, priority flag, suggestions and estimated probabilities for `emitted`, `substitution`, `insertion` and `deletion`. A deletion means one or more omitted reference words anchored here, usually before this word. It has no guaranteed acoustic location. Estimates are fitted on English audiobooks with Whisper Tiny and Parakeet. **Calibration may transfer poorly**, especially on other recognizers, languages or domains. Disable estimates with `estimate=False` or `--unfitted`. Missing confidence or approximate times yield null probabilities and a heuristic queue. Even without audio the text profile uses confidence and timestamps. These numbers cannot certify accuracy.

## Scheduling and state

`plan(report, seconds, context=0.4, method="auto", importance=0, disagreement_bonus=0)` returns clips in descending benefit per second with `start`, `end`, `indices`, `focus`, `text`, `reasons` and `benefit`. The budget caps the union of selected playback intervals on a 100 ms grid. It excludes seeking, reading, typing and replays. `illustrative_work_seconds` adds configurable `setup_seconds` per block and `correction_seconds` per expected error. Defaults of 1 and 4 are examples without human validation. This field is null if any selected probabilities are unavailable.

The exact dynamic program counts overlapping context once. Above `max_cells=8000000`, auto switches to greedy density selection. Explicit `method="exact"` raises for an oversized table. Raise the limit only when sufficient RAM and time are available. `method="greedy"` requests the fast approximation. The label `all` indicates all individually feasible positive positions fit together.

Set `importance=1` to double the value of priority positions (numbers, a fixed English vocabulary and glossary hits). `disagreement_bonus=1` gives the same extra weight to disagreements. These bonuses are additive, optional and independent of the reported probabilities. Use `advance(report, state, clip)` to charge the entire clip and exclude its covered positions. `skip=True` charges it as skipped. An explicitly corrected token index boosts future occurrences of the original normalized word. A cue edit alone provides no such feedback. Use `replan(report, total_seconds, state, ...)` after each action, passing the same scoring options. Save state only alongside the identical immutable report and never reuse it for a different transcript.

Source code is Apache-2.0. See NOTICE for the attribution of the fitted statistical profile.
