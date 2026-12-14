# Syllabraid

**Find the passages worth hearing again.** Give Syllabraid a recording, a timed transcript and a listening budget. It groups suspected errors into short clips, plays them in priority order and saves your corrections locally. You can also transcribe from scratch with Whisper or Parakeet.

[Try the demo](docs/DEMO.md) · [Install](#get-started) · [Independent proofreading API](syllabraid_proof/README.md) · [Research results](docs/PROOF-RESULTS.md) · [Mathematics](docs/PROOF-MATH.md) · [Privacy](#privacy-and-storage) · [Contributing](CONTRIBUTING.md)

![The proofreading queue playing a suspected name error with a glossary spelling and editable transcript](docs/proof.png)

**What the evidence supports.** At 5% playback, the 0.3 scheduler covered an average 19.15% of reference edits compared with 14.44% for 0.2 with matched context. Restoring missing call-reference words gave 19.28% and 14.45%. The comparison with the original unpadded queue was inconclusive. These are [simulations on 50 sources](docs/PROOF-RESULTS.md). Real editing time and final human accuracy have yet to be measured.

Syllabraid runs on the computer that starts the app. Once the software and models are installed, all local modes work without internet, an API key, a subscription, or a usage quota. The optional paid verifier is off by default.

## Get started

1. Extract the source ZIP to a writable folder. Keep the files together.
2. On **Windows 11 x64**, double-click **Start Syllabraid.cmd**. On **macOS**, open **Start Syllabraid.command**. On **Linux**, run `bash "Start Syllabraid.command"` in the extracted folder. The first launch downloads a checksum-verified version of [uv](https://docs.astral.sh/uv/), Python 3.12 if needed, and the locked packages. Keep the terminal open while using the app.
3. Click **Try proofreading**. The 88-second example includes an actual Whisper Tiny draft, a ten-second queue and a glossary. Press **R** to replay, **E** to edit, and **Ctrl+Enter** or **Cmd+Enter** to save and advance. No model download is needed for this demo.
4. Already have captions? Select **Import transcript** and pair a recording with JSON, CSV, SRT or VTT. Word times and confidence give the most useful results. Subtitle timings are approximate. Set a playback budget, listen, edit and export. You can also start in the ordinary editor.
5. To transcribe a new recording, select a model and click **Install models**. Start with **Fast + Parakeet TDT v3** for supported European languages on CPU, or **Whisper Base** for broader language coverage. Tiny needs less disk and memory. Check the language list before using Parakeet.
6. Try **a sample recording** or drop files onto the page. Click **Transcribe**. Open jobs in the library. Click a word or time to listen, use the pencil to edit a cue and the checkmark to save. Choose TXT, Markdown, JSON, SRT, VTT or CSV and click **Export**.

**Try a two-minute listening queue with local ASR.** Choose Adaptive, install Tiny and Parakeet, and open Advanced. Load [the linear algebra glossary](examples/linear-algebra.txt), leave the listening time at 120 seconds and transcribe an English lecture. Select **Proofread** to hear the new prioritized clips. **Start review** is the separate 0.2 whole-cue workflow. Open the glossary to jump to an occurrence. Inspect Model choices for the estimated risk and cost of each window. A short file may only use one model. For a quick demonstration with the bundled sample choose full effort and enter `gospel` in the review glossary.

![An Adaptive job in the editor showing the queue, glossary, CPU estimate and an uncertain passage](docs/adaptive.png)

For a reproducible disagreement demo, select **Maximum Offline**, **Whisper Base · EN**, English, and **Advanced → Second model → Parakeet TDT v3**. Install both and use the sample. On the tested CPU the engines differed on “Mr.” versus “mister”. The **Disputes** panel shows both readings. A highlighted word is a prompt to listen. Real repetitions and specialized terms can trigger warnings.

![Dark theme and original competing readings with synchronized playback](docs/review.png)

This is an early source release. The Linux x86-64 launcher and Chromium workflow were exercised in the cloud. There is no signed native installer. Windows, macOS and GPU operation need independent verification. If the browser does not open, visit [127.0.0.1:8765](http://127.0.0.1:8765) on the server computer. In a cloud workspace use its private desktop or a private loopback tunnel. Do not expose this single-user service publicly.

### Manual installation and terminal use

Use 64-bit Python 3.11–3.13, preferably 3.12. The commands below assume an activated virtual environment. Install just `.` for Whisper or choose the optional engines. No system FFmpeg executable is required for normal transcription.

```sh
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell instead
# .venv\Scripts\Activate.ps1
python -m pip install ".[parakeet,speakers]"
syllabraid models
syllabraid install tiny base.en parakeet
syllabraid gui
```

For the exact locked environment use `uv sync --locked --extra parakeet --extra speakers` instead of pip. Run subsequent commands in that environment. A wheel can also be installed with `python -m pip install "syllabraid-0.3.0-py3-none-any.whl[parakeet,speakers]"`.

```sh
syllabraid transcribe syllabraid/web/sample.flac --config example.json --out runs --format txt json vtt
syllabraid transcribe lecture.m4a --mode adaptive --effort .75 --review-seconds 120 --glossary examples/linear-algebra.txt --format json vtt
syllabraid transcribe interview.mp3 lecture.mp4 --mode fast --model parakeet --out runs
syllabraid install turbo speakers
syllabraid transcribe seminar.webm --mode accurate --model turbo --speakers 2 --terms "CUDA, CTranslate2" --out runs --format srt csv md
syllabraid jobs
syllabraid resume JOB_ID --out runs
```

Use `--language en` or omit it for automatic recognition outside Adaptive, `--device cpu`, `--threads 4`, `--precision int8`, `--threshold 0.78`, `--denoise`, and `--speakers -1` for automatic anonymous speaker clustering. A positive number supplies the count. Speaker labels are experimental, do not identify people and cannot separate simultaneous voices. **Verbatim** retains decoder wording, including mistakes and repetitions. **Cleaned** (`--clean`) only removes a small set of English fillers and normalizes spaces. Missing words and model hallucinations remain possible in either mode. Edited and cleaned cues preserve original words and timestamps in JSON. Text edits do not realign the audio.

### Review transcripts without an ASR engine

Install the standalone `syllabraid_proof-0.3.0-py3-none-any.whl` in a separate environment or run `python -m pip install ./syllabraid_proof` from the source directory. It needs only the Python standard library at runtime. The full app already includes this library. Choose one distribution per environment.

```sh
syllabraid-proof syllabraid/web/proof.json --seconds 10
syllabraid-proof words.json --audio lecture.wav --seconds 120 --output review.json
```

```python
from syllabraid_proof import analyze, load, plan

report = analyze(load("words.json"), glossary=["gradient | gradiant"])
for clip in plan(report, seconds=120)["queue"]:
    print(clip["start"], clip["end"], clip["text"], clip["reasons"])
```

See the [standalone reference](syllabraid_proof/README.md) for feedback, programmatic review, alternative readings and estimates without audio, or [connect a third-party pipeline](examples/proofread.py). Playback budgets exclude typing and replays. A missing confidence remains unknown.

### Use transcription as a Python dependency

```python
from syllabraid import Settings, transcribe

doc = transcribe("lecture.m4a", Settings(mode="adaptive", effort=0.75, review_seconds=120))
for item in doc["review"]:
    cue = doc["segments"][item["index"]]
    print(round(cue["start"], 1), cue["text"])
```

The [Python and CLI reference](docs/API.md) covers the offline API, custom adapters, reconciliation callbacks, cancellation and schema. [Examples](examples) show how to add Syllabraid to a captioning or research workflow. CLI and GUI jobs can be resumed. The Python function uses disposable storage.

### Choose a mode

| Mode | Local strategy | Network during inference |
|---|---|---|
| Fast | One greedy pass or Parakeet | None |
| Accurate | Beam five or Parakeet, retry risky windows | None |
| Adaptive | Estimate CPU costs, select Tiny or Parakeet per English window, optionally reserve extra work for retries | None |
| Maximum Offline | Two local decodes on each compatible speech window | None |
| Maximum Hybrid | Accurate plus optional adjudication of disagreements | Paid OpenAI request only with explicit consent and enough budget |

In Adaptive, `--effort` ranges from 0 for the cheaper predicted route to 1 for all Parakeet when `--reserve` is zero. `--reserve` is the fraction of extra work set aside for second passes. CPU quotes are estimates from one machine. Scores come from English audiobook speech and may be unreliable for new accents, meetings or technical language. The feature is opt-in. Users with one-window files should prefer Fast for a specific model.

With Whisper in the other comparison modes, leaving the second model empty compares beam five with greedy decoding. These are correlated. To cross-check a Parakeet primary, choose a Whisper secondary. Mode names describe how much work is requested. They do not guarantee an ordering of accuracy.

## Measured results

### 0.3 · What to listen to

The study evaluated 50 different sources, comprising 47 five-minute openings and three shorter complete recordings. It used one Whisper Tiny and one Parakeet transcript per recording across university lectures, talks, podcasts, interviews and financial calls. Ten inputs had added noise. The previous 1,400 short recordings were development and calibration material for 0.3.

| Strategy at 5% playback | Mean reference edit recall with repaired references |
|---|---:|
| Chronological playback | 4.08% |
| Lowest confidence first | 12.44% |
| 0.2 cue scores with equal context | 14.45% |
| Same estimates, greedy scheduling | 15.73% |
| Original unpadded 0.2 queue | 18.30% |
| 0.3 exact scheduling | 19.28% |
| Reference oracle | 42.35% |

The [frozen comparison](docs/PROOF-TABLES.md) gained 4.71 percentage points over equal-context 0.2 (paired 95% interval 3.27 to 6.39). Its reference filter missed 654 untimed call tokens. The [repaired comparison](docs/PROOF-REPAIRED.md) gained 4.84 points (3.40 to 6.52). The original unpadded queue covered more pooled edits than 0.3. Extra clip starts can erase the modeled advantage. Audio features did not clearly improve over transcript-only estimates.

[All findings and failures](docs/PROOF-RESULTS.md) · [Review effort](docs/PROOF-EFFORT.md) · [Reproduction](docs/PROOF-STUDY.md) · [Voluntary study kit](study/README.md)

![Reference edit recall across playback budgets in the frozen study](docs/review.svg)

### 0.2 · English CPU routing

**On 1,000 held-out English recordings, standalone Parakeet was most accurate.** The learned scheduler helped when CPU spending was constrained. At half effort, it made 224 fewer word edits than a duration-only scheduler at similar CPU cost. The WER difference was −1.16 percentage points (paired 95% speaker bootstrap interval −2.10 to −0.25). This was a secondary comparison.

| Policy | WER | CER | Decoder CPU seconds per audio hour |
|---|---:|---:|---:|
| Whisper Tiny greedy | 21.52% | 11.41% | 783 |
| Cheapest predicted route | 20.53% | 10.85% | 747 |
| Duration-only at half effort | 11.41% | 5.93% | 987 |
| Adaptive at half effort | 10.26% | 5.16% | 995 |
| Adaptive at 75% effort | 8.52% | 4.31% | 1,134 |
| Parakeet TDT v3 | **7.00%** | **3.55%** | 1,282 |
| Both models and span reconciliation | 7.92% | 4.01% | 2,065 |

The 75% setting used **11.54% less decoder CPU time** than Parakeet at the cost of 1.52 percentage points more WER. These measurements replay the same warm model calls, with one budget over the full cohort. A single short file cannot spend a fractional upgrade. Inference time varies with hardware and load. The profile underestimated absolute CPU time on the shared cloud host.

![CPU work and word error rate on the held-out speech panel](docs/cost.svg)

**For lectures, try a single model first.** On a 39-minute linear algebra recording, Tiny had the lowest caption disagreement (9.98% WER), followed by Parakeet (10.29%) and Adaptive (10.67%). In an exploratory two-minute review of the routed transcript, fitted risk surfaced 81 emitted word mismatches, compared with 18 in chronological order. The queue design was revised using this lecture. No human editing-time study has been completed.

To get fitted review scores with just one engine, select **Fast**, **English**, CPU int8 and Tiny or Parakeet with noise reduction off. The separate meeting, financial call, multilingual and small Turbo comparisons include failures as well as gains.

[Full report](docs/RESULTS-02.md) · [Tables and intervals](docs/TABLES.md) · [Reproduce](docs/STUDY.md) · [Numerical records](benchmarks/results-v02)

### 0.1 · earlier baseline

On 40 clean LibriSpeech clips (959 reference words), standalone Whisper Base English made 44 errors, Parakeet 24, the two-pass pair 25 and Whisper Large v3 Turbo 16. The pair improved on Base English but did not establish an advantage over Parakeet or Turbo. That result motivated routing before inference. The 0.2 panel uses new recordings, different model settings and timing boundaries. Compare policies on matched audio within each study.

[0.1 results](docs/RESULTS.md) · [Original protocol](docs/BENCHMARKS.md) · [Earlier numerical records](benchmarks/results)

## How it works

```mermaid
flowchart LR
    A[Audio or video] --> B[16 kHz PCM and Silero VAD]
    B --> C[Overlapping windows]
    C --> K{Adaptive?}
    K -->|Yes| L[Price windows and assign Tiny or Parakeet]
    L --> M[Estimate risk and spend optional reserve]
    M --> N[Rank passages and index terms]
    X[Existing timed transcript] --> R[Estimate word and omission risk]
    N --> R
    R --> Q[Schedule overlapping review intervals]
    Q --> J[Play, correct and export]
    J -->|Explicit feedback| Q
    K -->|No| D[Primary ASR]
    D --> E{Review needed?}
    E -->|Yes| F[Alternative ASR or search]
    D --> G[Time-aware alignment]
    F --> G
    G --> H[Calibrated span decisions]
    H -. Hybrid with consent .-> I[Astra vote or abstention]
    I --> N
    H --> N
    E -->|No| N
```

The [proofreading library](docs/PROOF-MATH.md) can run directly on someone else's transcript. Its dynamic program maximizes the estimated value of words covered, counting shared context once. The exact method requires monotone intervals and a bounded table. Very large problems switch to a labeled greedy approximation. The app keeps its original cue scheduler for compatibility.

[Adaptive](docs/ADAPTIVE.md) fits separate acoustic gain and CPU cost estimates. It spends the available work on windows with high expected edits avoided per extra CPU second. On a retry it keeps the full expert reading and flags aligned alternatives. Word and window probabilities use held-out calibration speakers. A second allocator prioritizes passages within the requested listening time.

In the other comparison modes the engine aligns words with dynamic programming and chooses between whole disputed phrases using a cost-sensitive two-candidate rule. It learns different reliability estimates **on disagreements** for the tested English pair. It keeps low-confidence spans, alternatives and loop warnings for review. It never asks a text model to rewrite the transcript. See the [equations, references and limitations](docs/METHOD.md).

[**Buzz**](https://github.com/chidiwilliams/buzz) provides a mature offline app with live input, translation and playback. [**WhisperX**](https://github.com/m-bain/whisperX) emphasizes batch inference, phoneme alignment and diarization. [**whisper.cpp**](https://github.com/ggml-org/whisper.cpp) targets efficient native inference on many devices. Syllabraid gives reviewers and developers a record of why a model was chosen, how uncertain a passage is, which alternatives were heard and what the reviewer changed. The [method notes](docs/ADAPTIVE.md) also discuss Vibe, stable-ts and related research. No live microphone or translation interface is included.

## Hardware and troubleshooting

* **CPU** — start with 2–4 threads and int8. Allow several GB of RAM, disk for models (about 77 MB for Tiny to 3.1 GB for Large v3) and about 115 MB per hour of PCM plus the input during conversion. The tested host had 16 GiB RAM. Two cached engines can require more memory than either alone. The application serializes files. It supports MP3, MP4, WAV, M4A, FLAC, WebM and other decodable media with an audio track.
* **Windows and RTX 5070 Ti** — use an up-to-date driver, CUDA 12.8-compatible CUDA 12 runtime and cuBLAS libraries. Follow [Faster-Whisper GPU setup](https://github.com/SYSTRAN/faster-whisper#gpu) for cuDNN 9 if required. Install the Microsoft Visual C++ x64 runtime if DLL loading fails. [CTranslate2 4.9.1](https://github.com/OpenNMT/CTranslate2/releases/tag/v4.9.1) added Blackwell targets to CUDA 12 release builds. This project pins 4.9.3. Prefer **float16** to GPU int8 on SM120. Try Turbo, then Large v3 if memory allows. No 5070 Ti performance estimate was measured.
* **Automatic device** — Whisper tries CUDA when detected, then CPU int8 on supported runtime failures. Select CPU explicitly if driver initialization fails. The Parakeet adapter uses int8 ONNX on CPU. Apple computers use CPU. Native Metal and DirectML acceleration are outside this release. Availability on older systems depends on Python wheels.
* **Trouble installing** — use a writable folder, check disk space and connectivity to GitHub, PyPI and Hugging Face, and retry installation in Model manager. On restricted networks install models on a connected computer and copy its model directory. For a port conflict use `syllabraid gui --port 8767`. Use the terminal command for detailed errors. See the [support matrix](docs/PLATFORMS.md) for verification status.
* **Long files** — cancel from the library or use Ctrl+C. Cancellation is cooperative between frames, decodes or speaker windows. Resume from the library or CLI. Completed ASR windows are saved. Interrupted conversion and speaker grouping restart their respective stages. The standard WAV cache has a practical limit just under 37 hours per file. Split longer recordings. Very large transcripts can slow browser rendering.

## Privacy and storage

The app has no analytics, remote scripts or hosted fonts. The local GUI sends recordings to its own loopback server. If that server runs in the cloud, files reside on that computer. Data in `~/.syllabraid` (override with `SYLLABRAID_HOME`) includes models, source media pending conversion, normalized audio, settings, checkpoints, review evidence, saved correction feedback and results. Use the library trash button to remove a job. Exports and source files you supplied are separate. Data is unencrypted. JSON includes original readings and terminology even after editing. Inspect it before sharing. See [SECURITY.md](SECURITY.md).

### Optional Astra verification

The [audio understanding guide](https://developers.openai.com/api/docs/guides/audio-understanding), [GPT-6.3 Astra model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) and [pricing](https://developers.openai.com/api/docs/pricing) were checked on 2026-12-13. Astra accepts inline audio on the Responses API. This adapter sends short mono PCM clips with candidate text, scores, context and vocabulary, requests strict JSON, and permits A, B or abstain. It sets `store: false`. Provider [retention policies](https://developers.openai.com/api/docs/guides/your-data) still apply. A clip can include speech between disputes. Only mocked API calls have been tested.

Supply your own `OPENAI_API_KEY` to the server process. Select Hybrid, enter a **per-file** USD limit, review the batch total and explicitly consent. CLI users must pass `--mode hybrid --budget 0.25 --consent` on the command line. Resuming the same job continues under that recorded consent and remaining limit. A new job gets a separate allowance.

Standard short-context list prices were $8 per million input tokens, $40 per million output tokens and 20 billed audio tokens per second. One minute of submitted audio alone is about $0.0096. A ten-second clip plus 500 text input and 200 output tokens would be about $0.0136. Actual costs depend on reasoning, usage, cache and pricing. The app conservatively reserves funds before each request, counting UTF-8 bytes, framing, 20 tokens/s and up to 1,024 output tokens. Reservations persist even on failure. If the next reservation exceeds the limit the transcript stays local. This can leave budget unused. Set account-side limits too. A local estimate cannot guarantee a provider invoice.

## Development and roadmap

See [CONTRIBUTING.md](CONTRIBUTING.md) for tests and development setup, the [changelog](CHANGELOG.md) for compatibility and the [roadmap](ROADMAP.md) for the next research and community priorities. Feedback on underrepresented languages, noisy dialogue and reproducible negative results is especially useful. Priorities are larger blinded trials against strong models, human timing references, natural meeting diarization, signed desktop releases, and measured Blackwell and Apple performance.

Original code is [Apache-2.0](LICENSE). [Third-party licenses](THIRD_PARTY.md) cover model downloads, sample audio, assets, dependencies and evaluation sources.
