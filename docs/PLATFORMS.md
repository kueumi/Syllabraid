# Compatibility and installation checks

| Target | Evidence for 0.4.0rc1 |
|---|---|
| Linux x86-64, Python 3.12.14, CPU | Local tests including installed Tiny, Base English, Parakeet and speaker checks passed. The 0.4 panel used Tiny and Parakeet. Earlier studies also exercised Turbo. Chromium smoke tests exercised Fast, Maximum Offline and Adaptive plus the proofreading demo, edits, resume, mobile layout and transcript import. A fresh virtual environment ran the wheel independently of a checkout. |
| Linux with Python 3.11 or 3.13 | In CI configuration. Local testing limited to 3.12. |
| Windows 11 x64 and macOS | Launch scripts and CI configuration included. No native run in this environment. Unsigned scripts may require manual installation. |
| NVIDIA RTX 5070 Ti | Target for the Whisper CUDA adapter. This host had no GPU. No throughput, allocation, memory or stability measurements. Adaptive and Parakeet use CPU. |
| Hybrid | Provider requests and spend controls exercised with mocks. No paid live call. |

The hosted CI workflows have not been run from this private workspace. The presence of a job in the matrix does not verify a platform. The release consists of source and two complementary Python wheels and their source distributions. It has no signed native installer.

## Installation and offline smoke test

Follow the [launcher or manual installation instructions](../README.md#get-started). To check the installation after downloading models, disconnect networking, run `syllabraid models`, and try the bundled demo. On another computer, copy the entire model directory, including the pinned tokenizer and configuration files. The browser assets and VAD resources are local.

For the target desktop use the [Windows test sheet](WINDOWS.md). For NVIDIA, follow the [hardware notes](TRANSCRIPTION.md#hardware-and-troubleshooting). Start with `--device cuda --precision float16 --mode fast --model turbo` so that a failing GPU is visible. Inspect the JSON candidate runtime. Then test `--device auto --precision auto` and perform a separate CPU-only run. Record driver, CUDA and runtime versions, memory usage, thermals and exact input duration with any performance report. Test a long recording and cancel/resume before committing to a large batch.

When upgrading, keep data and the original checkout separate. Extract the new source into a fresh directory or create a fresh virtual environment for the wheel. Keep the same model home for pinned weights. Completed older jobs can be opened. Finish interrupted jobs in the original version if recognition settings or model revisions have changed.
