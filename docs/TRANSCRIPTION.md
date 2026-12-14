# Transcription, hardware and privacy

[Proofreading quick start](../README.md) · [API](API.md) · [Windows validation](WINDOWS.md)

**Try a two-minute listening queue with local ASR.** Choose Adaptive, install Tiny and Parakeet, and open Advanced. Load [the linear algebra glossary](../examples/linear-algebra.txt), leave the listening time at 120 seconds and transcribe an English lecture. Select **Proofread** to hear the new prioritized clips. **Start review** is the separate 0.2 whole-cue workflow. Open the glossary to jump to an occurrence. Inspect Model choices for the estimated risk and cost of each window. A short file may only use one model. For a quick demonstration with the bundled sample choose full effort and enter `gospel` in the review glossary.

![An Adaptive job in the editor showing the queue, glossary, CPU estimate and an uncertain passage](adaptive.png)

For a reproducible disagreement demo, select **Maximum Offline**, **Whisper Base · EN**, English, and **Advanced → Second model → Parakeet TDT v3**. Install both and use the sample. On the tested CPU the engines differed on “Mr.” versus “mister”. The **Disputes** panel shows both readings. A highlighted word is a prompt to listen. Real repetitions and specialized terms can trigger warnings.

![Dark theme and original competing readings with synchronized playback](review.png)

This is an early source release. The Linux x86-64 launcher and Chromium workflow were exercised in the cloud. There is no signed native installer. Windows, macOS and GPU operation need independent verification. If the browser does not open, visit [127.0.0.1:8765](http://127.0.0.1:8765) on the server computer. In a cloud workspace use its private desktop or a private loopback tunnel. Do not expose this single-user service publicly.

### Manual installation and terminal use

Use 64-bit Python 3.11–3.13, preferably 3.12. The commands below assume an activated virtual environment. Install just `.` for Whisper or choose the optional engines. No system FFmpeg executable is required for normal transcription.

```sh
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell instead
# .venv\Scripts\Activate.ps1
python -m pip install ./syllabraid_proof ".[parakeet,speakers]"
syllabraid models
syllabraid install tiny base.en parakeet
syllabraid gui
```

For the exact locked environment use `uv sync --locked --extra parakeet --extra speakers` instead of pip. Run subsequent commands in that environment. Until publication, install **both** local wheel files together as shown in the [README](../README.md).

```sh
syllabraid transcribe syllabraid/web/sample.flac --config example.json --out runs --format txt json vtt
syllabraid transcribe lecture.m4a --mode adaptive --effort .75 --review-seconds 120 --glossary examples/linear-algebra.txt --format json vtt
syllabraid transcribe interview.mp3 lecture.mp4 --mode fast --model parakeet --out runs
syllabraid install turbo speakers
syllabraid transcribe seminar.webm --mode accurate --model turbo --speakers 2 --terms "CUDA, CTranslate2" --out runs --format srt csv md
syllabraid jobs
syllabraid resume JOB_ID --out runs
```

Use `--language en` or omit it for automatic recognition on multilingual Whisper. See the [language matrix](LANGUAGES.md) for Base English, Parakeet and Adaptive. Other controls include `--device cpu`, `--threads 4`, `--precision int8`, `--threshold 0.78`, `--denoise`, and `--speakers -1` for automatic anonymous speaker clustering. A positive number supplies the count. Speaker labels are experimental, do not identify people and cannot separate simultaneous voices. **Verbatim** retains decoder wording, including mistakes and repetitions. **Cleaned** (`--clean`) only removes a small set of English fillers and normalizes spaces. Missing words and model hallucinations remain possible in either mode. Edited and cleaned cues preserve original words and timestamps in JSON. Text edits do not realign the audio.

### Use transcription as a Python dependency

```python
from syllabraid import Settings, transcribe

doc = transcribe("lecture.m4a", Settings(mode="adaptive", effort=0.75, review_seconds=120))
for item in doc["review"]:
    cue = doc["segments"][item["index"]]
    print(round(cue["start"], 1), cue["text"])
```

The [Python and CLI reference](API.md) covers the offline API, custom adapters, reconciliation callbacks, cancellation and schema. [Examples](../examples) show how to add Syllabraid to a captioning or research workflow. CLI and GUI jobs can be resumed. The Python function uses disposable storage.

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

The [proofreading library](PROOF-MATH.md) can run directly on someone else's transcript. Its dynamic program maximizes the estimated value of words covered, counting shared context once. The exact method requires monotone intervals and a bounded table. Very large problems switch to a labeled greedy approximation. The app keeps its original cue scheduler for compatibility.

[Adaptive](ADAPTIVE.md) fits separate acoustic gain and CPU cost estimates. It spends the available work on windows with high expected edits avoided per extra CPU second. On a retry it keeps the full expert reading and flags aligned alternatives. Word and window probabilities use held-out calibration speakers. A second allocator prioritizes passages within the requested listening time.

In the other comparison modes the engine aligns words with dynamic programming and chooses between whole disputed phrases using a cost-sensitive two-candidate rule. It learns different reliability estimates **on disagreements** for the tested English pair. It keeps low-confidence spans, alternatives and loop warnings for review. It never asks a text model to rewrite the transcript. See the [equations, references and limitations](METHOD.md).

[**Buzz**](https://github.com/chidiwilliams/buzz) provides a mature offline app with live input, translation and playback. [**WhisperX**](https://github.com/m-bain/whisperX) emphasizes batch inference, phoneme alignment and diarization. [**whisper.cpp**](https://github.com/ggml-org/whisper.cpp) targets efficient native inference on many devices. Syllabraid gives reviewers and developers a record of why a model was chosen, how uncertain a passage is, which alternatives were heard and what the reviewer changed. The [method notes](ADAPTIVE.md) also discuss Vibe, stable-ts and related research. No live microphone or translation interface is included.

## Hardware and troubleshooting

* **CPU** — start with 2–4 threads and int8. Allow several GB of RAM, disk for models (about 77 MB for Tiny to 3.1 GB for Large v3) and about 115 MB per hour of PCM plus the input during conversion. The tested host had 16 GiB RAM. Two cached engines can require more memory than either alone. The application serializes files. It supports MP3, MP4, WAV, M4A, FLAC, WebM and other decodable media with an audio track.
* **Windows and RTX 5070 Ti** — use an up-to-date driver, CUDA 12.8-compatible CUDA 12 runtime and cuBLAS libraries. Follow [Faster-Whisper GPU setup](https://github.com/SYSTRAN/faster-whisper#gpu) for cuDNN 9 if required. Install the Microsoft Visual C++ x64 runtime if DLL loading fails. [CTranslate2 4.9.1](https://github.com/OpenNMT/CTranslate2/releases/tag/v4.9.1) added Blackwell targets to CUDA 12 release builds. This project pins 4.9.3. Prefer **float16** to GPU int8 on SM120. Try Turbo, then Large v3 if memory allows. No 5070 Ti performance estimate was measured.
* **Automatic device** — Whisper tries CUDA when detected, then CPU int8 on supported runtime failures. Select CPU explicitly if driver initialization fails. The Parakeet adapter uses int8 ONNX on CPU. Apple computers use CPU. Native Metal and DirectML acceleration are outside this release. Availability on older systems depends on Python wheels.
* **Trouble installing** — use a writable folder, check disk space and connectivity to GitHub, PyPI and Hugging Face, and retry installation in Model manager. On restricted networks install models on a connected computer and copy its model directory. For a port conflict use `syllabraid gui --port 8767`. Use the terminal command for detailed errors. See the [support matrix](PLATFORMS.md) for verification status.
* **Long files** — cancel from the library or use Ctrl+C. Cancellation is cooperative between frames, decodes or speaker windows. Resume from the library or CLI. Completed ASR windows are saved. Interrupted conversion and speaker grouping restart their respective stages. The standard WAV cache has a practical limit just under 37 hours per file. Split longer recordings. Very large transcripts can slow browser rendering.

## Privacy and storage

The app has no analytics, remote scripts or hosted fonts. The local GUI sends recordings to its own loopback server. If that server runs in the cloud, files reside on that computer. Data in `~/.syllabraid` (override with `SYLLABRAID_HOME`) includes models, source media pending conversion, normalized audio, settings, checkpoints, review evidence, saved correction feedback and results. Use the library trash button to remove a job. Exports and source files you supplied are separate. Data is unencrypted. JSON includes original readings and terminology even after editing. Inspect it before sharing. See [SECURITY.md](../SECURITY.md).

### Optional Astra verification

The [audio understanding guide](https://developers.openai.com/api/docs/guides/audio-understanding), [GPT-6.3 Astra model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) and [pricing](https://developers.openai.com/api/docs/pricing) were checked on 2026-12-13. Astra accepts inline audio on the Responses API. This adapter sends short mono PCM clips with candidate text, scores, context and vocabulary, requests strict JSON, and permits A, B or abstain. It sets `store: false`. Provider [retention policies](https://developers.openai.com/api/docs/guides/your-data) still apply. A clip can include speech between disputes. Only mocked API calls have been tested.

Enable the server explicitly with `SYLLABRAID_ENABLE_CLOUD=1`. Supply your own `OPENAI_API_KEY` to the server process. Select Hybrid, enter a **per-file** USD limit, review the batch total and explicitly consent. CLI users must pass `--mode hybrid --budget 0.25 --consent` on the command line. Resume requires renewed confirmation or `resume JOB_ID --consent` under the remaining limit. See the [complete data flow](../PRIVACY.md). A new job gets a separate allowance.

Standard short-context list prices were $8 per million input tokens, $40 per million output tokens and 20 billed audio tokens per second. One minute of submitted audio alone is about $0.0096. A ten-second clip plus 500 text input and 200 output tokens would be about $0.0136. Actual costs depend on reasoning, usage, cache and pricing. The app conservatively reserves funds before each request, counting UTF-8 bytes, framing, 20 tokens/s and up to 1,024 output tokens. Reservations persist even on failure. If the next reservation exceeds the limit the transcript stays local. This can leave budget unused. Set account-side limits too. A local estimate cannot guarantee a provider invoice.
