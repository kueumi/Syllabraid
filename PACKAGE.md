# Syllabraid

Find the passages in an existing transcript worth hearing again. The local editor pairs a timed draft with a recording, prioritizes possible errors within a playback allowance and keeps the reviewer in control of every edit. A separate workflow can transcribe audio through local Whisper and Parakeet models.

Use Python 3.11–3.13 and an isolated environment. This prerelease requires the matching **syllabraid-proof** distribution. Install both local wheels together if using a candidate outside a package index. For only the Python review API and command-line planner, install **syllabraid-proof** alone.

```sh
syllabraid-proof --demo
syllabraid gui
```

Choose **Try the demo** for a real 88-second audiobook and a ten-second queue. No speech model download is required. Import Whisper JSON, captions, CSV or timestamped JSON with optional audio. TXT produces line prompts only. English word estimates depend on the quality of supplied timestamps and confidence. Playback budgets exclude manual edits and replays. Check important passages independently.

The app is a single-user loopback service with unencrypted local storage. Use trusted media and do not expose its port. Optional model installation requires network access. Only the separate, explicitly authorized paid Hybrid ASR mode uses an external verification API. No human speedup is established. Windows, macOS and GPU testing is pending for this beta candidate.

Original code is Apache-2.0. The bundled audio and related examples derive from LibriSpeech dev-clean, © 2014 Vassil Panayotov, [OpenSLR 12](https://www.openslr.org/12), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the included THIRD_PARTY.md for asset notices and changes.
