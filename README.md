# Syllabraid

**Offline transcription with a second opinion you can hear.** Transcribe a recording, jump to a disputed phrase, see what each decoder heard, and save your edit. Keep the original candidates and timing evidence alongside the reviewed transcript.

[Get started](#get-started) · [Measurements](#measured-results) · [How decisions work](docs/METHOD.md) · [Privacy](#privacy-and-storage) · [Contributing](CONTRIBUTING.md)

![Syllabraid showing the file drop area, four transcription modes, model and language selection](docs/home.png)

Syllabraid runs on the computer that starts the app. Once the software and models are installed, all local modes work without internet, an API key, a subscription, or a usage quota. The optional paid verifier is off by default.

## Get started

1. Extract the source ZIP to a writable folder. Keep the files together.
2. On **Windows 11 x64**, double-click **Start Syllabraid.cmd**. On **macOS**, open **Start Syllabraid.command**. On **Linux**, run `bash "Start Syllabraid.command"` in the extracted folder. The first launch downloads a checksum-verified version of [uv](https://docs.astral.sh/uv/), Python 3.12 if needed, and the locked packages. Keep the terminal open while using the app.
3. In the browser, select a model and click **Install models**. Start with **Fast + Parakeet TDT v3** for supported European languages on CPU, or **Whisper Base** for broader language coverage. Tiny needs less disk and memory. Check the language list before using Parakeet.
4. Try **a sample recording** or drop files onto the page. Click **Transcribe**. Open jobs in the library. Click a word or time to listen, use the pencil to edit a cue and the checkmark to save. Choose TXT, Markdown, JSON, SRT, VTT or CSV and click **Export**.

For a reproducible disagreement demo, select **Maximum Offline**, **Whisper Base · EN**, English, and **Advanced → Second model → Parakeet TDT v3**. Install both and use the sample. On the tested CPU the engines differed on “Mr.” versus “mister”. The **Disputes** panel shows both readings. A highlighted word is a review prompt, not proof of a mistake.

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
syllabraid install base.en parakeet
syllabraid gui
```

For the exact locked environment use `uv sync --locked --extra parakeet --extra speakers` instead of pip. Run subsequent commands in that environment. A wheel can also be installed with `python -m pip install "syllabraid-0.1.0-py3-none-any.whl[parakeet,speakers]"`.

```sh
syllabraid transcribe syllabraid/web/sample.flac --config example.json --out runs --format txt json vtt
syllabraid transcribe interview.mp3 lecture.mp4 --mode fast --model parakeet --out runs
syllabraid install turbo speakers
syllabraid transcribe seminar.webm --mode accurate --model turbo --speakers 2 --terms "CUDA, CTranslate2" --out runs --format srt csv md
syllabraid jobs
syllabraid resume JOB_ID --out runs
```

Use `--language en` or omit it for automatic recognition, `--device cpu`, `--threads 4`, `--precision int8`, `--threshold 0.78`, `--denoise`, and `--speakers -1` for automatic anonymous speaker clustering. A positive number supplies the count. Speaker labels are experimental, do not identify people and cannot separate simultaneous voices. **Verbatim** retains decoder wording, including mistakes and repetitions. **Cleaned** (`--clean`) only removes a small set of English fillers and normalizes spaces. Missing words and model hallucinations remain possible in either mode. Edited and cleaned cues preserve original words and timestamps in JSON. Text edits do not realign the audio.

### Choose a mode

| Mode | Local strategy | Network during inference |
|---|---|---|
| Fast | One greedy pass or Parakeet | None |
| Accurate | Beam five or Parakeet, retry risky windows | None |
| Maximum Offline | Two local decodes on each compatible speech window | None |
| Maximum Hybrid | Accurate plus optional adjudication of disagreements | Paid OpenAI request only with explicit consent and enough budget |

With Whisper, leaving the second model empty compares beam five with greedy decoding. These are correlated. To cross-check a Parakeet primary, choose a Whisper secondary. Mode names describe how much work is requested. They do not guarantee an ordering of accuracy.

## Measured results

Small CPU trials on public audio, with human reference transcripts. Lower word error rate (WER) is better. Pair means Maximum Offline with Whisper first and Parakeet second. Each panel uses Base English except FLEURS, which uses multilingual Base. Clean and noisy use the same 40 speakers. No paid calls were made.

| Panel | Clips | Whisper Base | Parakeet v3 | Pair |
|---|---:|---:|---:|---:|
| LibriSpeech test-clean | 40 | 4.59% | **2.50%** | 2.61% |
| Same clips with 10 dB white noise | 40 | 7.30% | 4.07% | **3.96%** |
| French and Spanish FLEURS | 20 | 15.89% | **2.97%** | 3.39% |
| Earnings-22 financial calls | 12 | 18.84% | **17.45%** | 17.73% |

**Standalone Whisper Large v3 Turbo had the lowest clean WER, 1.67% (16 errors in 959 words).** It took 633 seconds on this CPU. Background activity overlapped some measurements, particularly Turbo. These timings are indicative. Turbo was only run on the clean panel.

On clean speech the pair reduced WER versus standalone Base English by **1.98 percentage points** (paired speaker bootstrap 95% interval 0.40 to 3.94). It took 115 seconds for 374 seconds of audio, versus 46 for Base English and 45 for Parakeet. **We did not establish that the pair beats Parakeet or Turbo.** The reasons to add the second pass are reviewable alternatives and the opportunity to correct a weaker first pass. The full tables include a stronger standalone Turbo run, character errors, memory, timing alignment, constructed dialogue, cost and limitations.

[All results](docs/RESULTS.md) · [Reproduction instructions](docs/BENCHMARKS.md) · [Per-clip records](benchmarks/results)

## How it works

```mermaid
flowchart LR
    A[Audio or video] --> B[16 kHz PCM and Silero VAD]
    B --> C[Overlapping windows]
    C --> D[Primary ASR]
    D --> E{Review needed?}
    E -->|Yes| F[Alternative ASR or search]
    D --> G[Time-aware alignment]
    F --> G
    G --> H[Calibrated span decisions]
    H -. Hybrid with consent .-> I[Astra vote or abstention]
    I --> J[Review and export]
    H --> J
    E -->|No| J
```

The engine aligns words with dynamic programming and chooses between whole disputed phrases using a cost-sensitive two-candidate rule. It learns different reliability estimates **on disagreements** for the tested English pair. It keeps low-confidence spans, alternatives and loop warnings for review. It never asks a text model to rewrite the transcript. See the [equations, references and limitations](docs/METHOD.md).

[**Buzz**](https://github.com/chidiwilliams/buzz) provides a mature offline app with live input, translation and playback. [**WhisperX**](https://github.com/m-bain/whisperX) emphasizes batch inference, phoneme alignment and diarization. [**whisper.cpp**](https://github.com/ggml-org/whisper.cpp) targets efficient native inference on many devices. Syllabraid focuses on a specific editing problem. Where did recognizers disagree, how strong was each reading, and what exactly did the reviewer change? Use the JSON audit trail to inspect the answers. No live microphone or translation interface is included.

## Hardware and troubleshooting

* **CPU** — start with 2–4 threads and int8. Allow several GB of RAM, disk for models (about 77 MB for Tiny to 3.1 GB for Large v3) and about 115 MB per hour of PCM plus the input during conversion. The tested host had 16 GiB RAM. Two cached engines can require more memory than either alone. The application serializes files. It supports MP3, MP4, WAV, M4A, FLAC, WebM and other decodable media with an audio track.
* **Windows and RTX 5070 Ti** — use an up-to-date driver, CUDA 12.8-compatible CUDA 12 runtime and cuBLAS libraries. Follow [Faster-Whisper GPU setup](https://github.com/SYSTRAN/faster-whisper#gpu) for cuDNN 9 if required. Install the Microsoft Visual C++ x64 runtime if DLL loading fails. [CTranslate2 4.9.1](https://github.com/OpenNMT/CTranslate2/releases/tag/v4.9.1) added Blackwell targets to CUDA 12 release builds. This project pins 4.9.3. Prefer **float16** to GPU int8 on SM120. Try Turbo, then Large v3 if memory allows. No 5070 Ti performance estimate was measured.
* **Automatic device** — Whisper tries CUDA when detected, then CPU int8 on supported runtime failures. Select CPU explicitly if driver initialization fails. The Parakeet adapter uses int8 ONNX on CPU. Apple computers use CPU. Native Metal and DirectML acceleration are outside this release. Availability on older systems depends on Python wheels.
* **Trouble installing** — use a writable folder, check disk space and connectivity to GitHub, PyPI and Hugging Face, and retry installation in Model manager. On restricted networks install models on a connected computer and copy its model directory. For a port conflict use `syllabraid gui --port 8767`. Use the terminal command for detailed errors.
* **Long files** — cancel from the library or use Ctrl+C. Cancellation is cooperative between frames, decodes or speaker windows. Resume from the library or CLI. Completed ASR windows are saved. Interrupted conversion and speaker grouping restart their respective stages. The standard WAV cache has a practical limit just under 37 hours per file. Split longer recordings. Very large transcripts can slow browser rendering.

## Privacy and storage

The app has no analytics, remote scripts or hosted fonts. The local GUI sends recordings to its own loopback server. If that server runs in the cloud, files reside on that computer. Data in `~/.syllabraid` (override with `SYLLABRAID_HOME`) includes models, source media pending conversion, normalized audio, settings, checkpoints and results. Use the library trash button to remove a job. Exports and source files you supplied are separate. Data is unencrypted. JSON includes original readings and terminology even after editing. Inspect it before sharing. See [SECURITY.md](SECURITY.md).

### Optional Astra verification

The [audio understanding guide](https://developers.openai.com/api/docs/guides/audio-understanding), [GPT-6.3 Astra model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) and [pricing](https://developers.openai.com/api/docs/pricing) were checked on 2026-12-13. Astra accepts inline audio on the Responses API. This adapter sends short mono PCM clips with candidate text, scores, context and vocabulary, requests strict JSON, and permits A, B or abstain. It sets `store: false`. Provider [retention policies](https://developers.openai.com/api/docs/guides/your-data) still apply. A clip can include speech between disputes. Only mocked API calls have been tested.

Supply your own `OPENAI_API_KEY` to the server process. Select Hybrid, enter a **per-file** USD limit, review the batch total and explicitly consent. CLI users must pass `--mode hybrid --budget 0.25 --consent` on the command line. Resuming the same job continues under that recorded consent and remaining limit. A new job gets a separate allowance.

Standard short-context list prices were $8 per million input tokens, $40 per million output tokens and 20 billed audio tokens per second. One minute of submitted audio alone is about $0.0096. A ten-second clip plus 500 text input and 200 output tokens would be about $0.0136. Actual costs depend on reasoning, usage, cache and pricing. The app conservatively reserves funds before each request, counting UTF-8 bytes, framing, 20 tokens/s and up to 1,024 output tokens. Reservations persist even on failure. If the next reservation exceeds the limit the transcript stays local. This can leave budget unused. Set account-side limits too. A local estimate cannot guarantee a provider invoice.

## Development and roadmap

See [CONTRIBUTING.md](CONTRIBUTING.md) for tests and development setup. Feedback on underrepresented languages, noisy dialogue and reproducible negative results is especially useful. Priorities are larger blinded trials against strong models, human timing references, natural meeting diarization, signed desktop releases, and measured Blackwell and Apple performance.

Original code is [Apache-2.0](LICENSE). [Third-party licenses](THIRD_PARTY.md) cover model downloads, sample audio, assets, dependencies and evaluation sources.
