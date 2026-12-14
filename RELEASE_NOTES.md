# Syllabraid 0.4.0 RC1 · Public beta

Already have a transcript? Give Syllabraid a playback budget. It turns the draft into a short list of passages worth hearing again. Listen with context, make your own corrections and export a reviewed copy. Proofreading works offline without a speech model, account or API key.

**Start with the 42-second walkthrough** in Syllabraid-demo.mp4. Use Syllabraid-demo.vtt for captions. The recording and transcript excerpt are adapted from LibriSpeech dev-clean 1272-128104-0004, © 2014 Vassil Panayotov, [OpenSLR 12](https://www.openslr.org/12/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The audio was trimmed, faded and transcoded.

## Choose a download

- **Editor** — download Syllabraid-0.4.0rc1.zip and the checksum list. Extract to a writable folder. Start Syllabraid.cmd runs the Windows setup. On Linux or macOS run `bash "Start Syllabraid.command"`. The first setup needs internet. Choose **Try the demo** for an 88-second draft with a ten-second queue. Keep the server on your own computer. [Windows and GPU checklist](https://github.com/kueumi/Syllabraid/blob/main/docs/WINDOWS.md)
- **Proof alone** — with Python 3.11+ in an isolated environment run `python -m pip install --no-index syllabraid_proof-0.4.0rc1-py3-none-any.whl` and then `syllabraid-proof --demo`. No runtime dependencies. From the extracted source use `python -m syllabraid_proof --demo`.
- **Full Python install** — use Python 3.11–3.13 in a new environment. Install both matching wheels together with `python -m pip install syllabraid_proof-0.4.0rc1-py3-none-any.whl syllabraid-0.4.0rc1-py3-none-any.whl`. This also fetches application dependencies. Run `syllabraid gui`.
- **Source distributions** — two .tar.gz files for Python builds. Use the project ZIP for launcher scripts, research code and tests. The separate pilot kit is for facilitators who have checked permission and consent requirements.

Do not mix earlier private RC builds with this release. The public beta candidate retains version 0.4.0rc1. Check SHA-256 and use a new environment. Finish interrupted jobs with the original version.

## What to try

Import Whisper JSON, timestamped JSON, CSV, SRT or WebVTT. A recording adds playback, cue editing and saved progress. Untimed text gives line-level prompts. Switch from Auto to **Exact · quality** to maximize estimated coverage on the planner's time grid. The larger table takes more memory and CPU. It stops above the explicit limit. Optional per-start costs account for moving between passages.

Mark English drafts explicitly to enable fitted estimates when real word timing and confidence are available. Other languages use experimental heuristic ordering. The eight-language speech checks establish basic compatibility only. Keep original subtitle files because editing can reflow cues.

## Evidence and limits

On four full English recordings with two transcripts each, Auto covered 13.22% of reference edits at a 5% listening budget. Lowest confidence first covered 10.27%. Auto lost on one lecture. Exact covered 19.35% with fitted scores and 19.72% with raw uncertainty. No demonstrated human time savings. Missed speech can be invisible. [Study](https://github.com/kueumi/Syllabraid/blob/main/docs/RESULTS-04.md) · [Language matrix](https://github.com/kueumi/Syllabraid/blob/main/docs/LANGUAGES.md)

Linux CPU and Chromium workflows were exercised. Windows, macOS, Blackwell, screen readers and live paid verification need independent testing. Unsigned beta. The local server has no login. Do not expose it. Cloud comparison is off by default and requires your own key, operator opt-in, consent and budget. Get permission before recording or processing. JSON retains original evidence.

Please use [Issues](https://github.com/kueumi/Syllabraid/issues/new/choose) for reproducible, non-sensitive feedback and [private advisories](https://github.com/kueumi/Syllabraid/security/advisories/new) for security reports. Include no personal recordings, transcripts, keys or job folders.
