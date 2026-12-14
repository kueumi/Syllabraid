# Syllabraid

**Which parts of this transcript should I listen to again?** Give Syllabraid a draft and a time budget. It groups possible errors into short clips, explains why each was selected and lets you decide what to change. Everything needed for proofreading runs offline.

[42-second walkthrough](docs/DEMO.md) · [Languages](docs/LANGUAGES.md) · [Python API and CLI](syllabraid_proof/README.md) · [Check a lecture](docs/LECTURES.md) · [Full-recording results](docs/RESULTS-04.md) · [Release checklist](docs/RELEASE.md)

![An offline transcript editor showing a ten-second queue and the suggestion Birket Foster beside the original draft](docs/proof.png)

**Public beta candidate 0.4.0rc1** · Apache-2.0 · Verified on Linux CPU with Python 3.12. Windows, macOS and GPU runs are pending. No evidence of time saved by human reviewers yet.

## Get started

### Try it with Python and no dependencies

With Python 3.11 or newer, open the extracted source directory and run the first command. The second uses a real, imperfect draft from the bundled recording.

```sh
python -m syllabraid_proof --demo
python -m syllabraid_proof syllabraid/web/proof.json --seconds 10 --summary
```

The fictional lecture returns a 3.7-second queue under a four-second cap. One suggested check is “eye gen value” against “eigenvalue”. The library never changes the words. To install just Proof from the downloaded wheel, use an active virtual environment.

```sh
python -m pip install --no-index syllabraid_proof-0.4.0rc1-py3-none-any.whl
syllabraid-proof lecture.json --seconds 120 --switch-seconds 2 --summary
syllabraid-proof captions.vtt --seconds 45 --output review.json
syllabraid-proof notes.txt --summary
```

The last three commands use your files. A switch allowance reserves time per clip start. The default is zero. Replays, reading and edits take additional time.

### Use the editor

1. Extract the **source ZIP** into a writable folder. On Windows 11 x64 launch **Start Syllabraid.cmd**, on macOS **Start Syllabraid.command**, or on Linux run `bash "Start Syllabraid.command"`. First setup downloads checksum-verified uv, Python 3.12 if needed and locked dependencies. Keep the terminal open. See [desktop setup](docs/PLATFORMS.md) and [Windows and RTX 5070 Ti checks](docs/WINDOWS.md).
2. Choose **Try the demo** for a real 88-second recording, ten seconds of prioritized playback and no speech model download. Press **R** to replay, **E** to edit and **Ctrl+Enter** or **Cmd+Enter** to save and advance.
3. Choose **Import transcript**. A transcript alone gives a temporary checklist. Add its recording for synchronized playback, editable cues, saved progress and export to TXT, Markdown, JSON, CSV, SRT or VTT. Already have only audio? [Transcribe locally with Whisper or Parakeet](docs/TRANSCRIPTION.md).

For manual full installation use Python 3.11–3.13 in a clean virtual environment. From source run `python -m pip install ./syllabraid_proof ".[parakeet,speakers]"`. Alternatively, install both downloaded wheels together and run the editor.

```sh
python -m pip install syllabraid_proof-0.4.0rc1-py3-none-any.whl "syllabraid-0.4.0rc1-py3-none-any.whl[parakeet,speakers]"
syllabraid gui
```

The two wheels now work together. Use a new environment when upgrading from 0.3. This candidate has no signed installer. No public package index entry is assumed.

## Bring a transcript

| Input | Available evidence |
|---|---|
| Whisper JSON or JSONL with timed words and probabilities | Local English risk estimates, positions, alternatives and reasons |
| Timed JSON or CSV without confidence | Word times and heuristic prompts |
| Caption-only Whisper or whisper.cpp JSON, SRT, WebVTT | Approximate word times within cues, heuristic ordering |
| Plain text | Line and column prompts for repetition, uncertainty markers and glossary aliases |
| Recording with a timed transcript | All the above timed features plus editing and playback in the app |

Use one ordered track. For an English draft, check **English transcript** at import or supply `--language en` to the standalone planner. Unlabelled or non-English material uses heuristic cues without fitted probabilities. Chinese and Japanese captions use approximate character units. See [compatibility and testing](docs/LANGUAGES.md). Word-level confidence makes the most difference to what can be estimated. The English profile was fitted on audiobooks. Scores may transfer poorly to other engines and domains. A missing sentence may leave no evidence in the transcript.

```python
from syllabraid_proof import analyze, load, plan

report = analyze(load("lecture.json"), language="en", glossary=["eigenvalue | eye gen value"])
review = plan(report, seconds=120, importance=1)
for clip in review["queue"]:
    print(clip["start"], clip["end"], clip["text"], clip["reasons"])
```

[Standalone reference](syllabraid_proof/README.md) · [Recognizer adapters](examples/proofread.py) · [Application API](docs/API.md) · [Examples](examples)

## Why schedule clips?

Low-confidence words can cluster. One passage can cover several of them and share their surrounding context. The exact solver maximizes the supplied value within a discretized allowance. The default switches to a labeled greedy approximation when the table would exceed eight million cells. In the editor choose **Schedule → Exact · quality → Update queue**, or check **Exact scheduling** for a timed checklist. The GUI's explicit option allows 64 million cells. It stops at the limit and preserves the saved queue.

```sh
syllabraid-proof lecture.json --language en --seconds 120 --method exact --max-cells 64000000 --summary
```

On the eight study transcripts at 5% playback, median planning CPU was 1.581 s with Exact and 0.039 s with Auto. The traceback alone can use about 61 MiB at the larger limit. Exact maximizes the supplied scores on a 100 ms grid. It cannot know the true errors or the time you need to correct them. [Cost, assumptions and limits](docs/PROOF-MATH.md).

```mermaid
flowchart LR
    A[Timed transcript] --> B[Estimate or flag risk]
    D[Optional local ASR] --> A
    B --> C[Schedule shared context]
    C --> E[Checklist or local player]
    E --> F[Human edits and export]
    F -->|Optional feedback| C
    G[Plain text] --> H[Line prompts]
```

[Whisper](https://github.com/openai/whisper) and [whisper.cpp](https://github.com/ggml-org/whisper.cpp) generate transcripts. [Buzz](https://github.com/chidiwilliams/buzz) provides a desktop transcription workflow. [Subtitle Edit](https://github.com/SubtitleEdit/subtitleedit) offers subtitle authoring and timing tools. Syllabraid can work downstream of these tools when you have limited review time. It reflows imported cues, so retain the original file for subtitle layout.

## What the measurements show

Four complete English recordings, 29–123 minutes each, produced eight transcripts with Whisper Tiny and Parakeet v3. At a 5% listening budget, mean reference-edit coverage was as follows.

| Strategy | Mean coverage |
|---|---:|
| Lowest confidence first | 10.27% |
| Transcript only, automatic solver | 13.22% |
| Transcript only, exact | 19.35% |
| Raw uncertainty, exact | 19.72% |

The default lost on one lecture. Exact scheduling helped on this sample. The fitted scores did not establish an advantage over raw uncertainty with the same optimizer. The comparison uses four recording-level pairs. Deletion anchors can overstate what a listener actually hears. These results measure scheduled coverage. Human correction time and final accuracy remain open questions.

[Full findings and reproduction](docs/RESULTS-04.md) · [All measurements](docs/TABLES-04.md) · [Audit](docs/AUDIT-04.md) · [Math and limits](docs/PROOF-MATH.md) · [Earlier 50-source study](docs/PROOF-RESULTS.md) · [ASR benchmarks](docs/RESULTS-02.md)

## Privacy and participation

Proof needs no account, network, recognizer or API key. The optional app runs on the machine that starts it. Use only private loopback access. Saved jobs are unencrypted under `~/.syllabraid` by default. Edited JSON may retain original text. Obtain permission before recording, processing or sharing. The paid Hybrid mode is disabled by default and requires a separate enable flag, your own key, consent and a per-file allowance. [What leaves the device](PRIVACY.md) · [Publication audit](SECURITY-AUDIT.md) · [Legal inventory](LEGAL-INVENTORY.md) · [Storage and costs](docs/TRANSCRIPTION.md#privacy-and-storage) · [Security policy](SECURITY.md)

Maintained by **@kueumi**. Syllabraid is independent of OpenAI, NVIDIA and the institutions named in the benchmarks. Review consequential outputs manually.

A minimal synthetic import fixture, a reproducible failure or a keyboard-only demo check makes a useful first contribution. Keep personal recordings and participant data private.

[Contribute](CONTRIBUTING.md) · [Feedback](docs/LAUNCH.md) · [Voluntary pilot kit](study/README.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Third-party notices](THIRD_PARTY.md)
