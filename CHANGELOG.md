# Changelog

## 0.4.0rc1 · 2026-12-14 UTC · public beta candidate

- The unpublished public-beta rebuild retains the original RC1 history. Use the new matching wheels together. Earlier private files with the same version have different hashes.
- Adds the Exact quality selector with a bounded table and explicit failure above the requested limit. Adds a model language matrix, CJK caption units and direction-aware editing. Unlabelled or non-English imports use heuristic scores without the English profile.
- Disables runtime telemetry before imports, adds an operator opt-in for paid verification, reconfirms paid resumes and hardens local request and upload handling. Includes a privacy notice, legal inventory, dependency ledger and security audit.
- Leads with the standalone offline planner. The editor uses the transcript-only scoring profile by default. Audio playback remains available. WAV feature scoring is opt-in through the library and CLI.
- Adds a fictional zero-download demo, whisper.cpp offsets, Whisper JSONL, plain-text prompts and temporary checklists without audio. Import with a recording for saved editing and glossary support.
- Supports an optional per-start charge and gap playback within the same budget. Added charged seconds to clip and plan outputs, cached queue validation by revision and independent exhaustive playback tests. Existing callers retain zero switch cost.
- Ships pinned full-recording measurement scripts and numeric data. Auto scheduling lost on one lecture. Exact scheduling of raw confidence was competitive with the fitted variant. No volunteer results.
- Separates the wheels. Install Proof alone or both together in a new environment. The app depends on the matching Proof release. Older corrected cues and evidence remain separate. Finish interrupted work in its originating version.
- Adds double builds, install and uninstall checks, a facilitator timer and paired analysis, Windows test instructions and launch materials. No public release has been made from this workspace.

## 0.3.0 · 2026-12-13

* Added an independent offline Python package and CLI for time-budgeted proofreading. It imports timed JSON, CSV, SRT or VTT, optionally reads WAV, and returns structured probabilities, selection reasons and review state.
* Added shared-context scheduling, a large-input fallback and a dedicated local editor with autoplay, keyboard controls, progress, explicit term feedback, import and an 88-second model-free demo. Review edits preserve original evidence. Ordinary and review edits check for stale UI revisions.
* Kept the original ASR modes and review queue. JSON can now include revision, proofreading state, imported source and approximate timing fields. Imported words may have null confidence. Cue edits do not realign original times.
* Included in the source archive a prospective evaluation design, numerical records and reproducible reports for 50 long-form sources, including the failed call-reference extraction, repaired results and a negative selective-inference pilot. No human benefit is assumed. A voluntary pilot kit is available separately.
* Distribution includes the full app and a standalone library wheel. Avoid installing both into the same environment. No ASR model weights or private benchmark recordings are bundled.

## 0.2.0 · 2026-12-13

### Added

* Opt-in Adaptive mode for English CPU int8. The default mode remains Accurate. A learned policy assigns work between Tiny and Parakeet within a predicted budget. An optional reserve funds selective full-window checks.
* Separate fitted error estimates for words and windows in Adaptive and supported single-model Fast jobs, an audit of routing and timings, and a review queue constrained by listening time.
* UTF-8 glossary import, spoken aliases, clickable terminology matches, keyboard navigation, review playback and edit shortcuts.
* Documented offline Python function, decoder and reconciliation protocols, callbacks, two examples and CLI controls for computation and review.
* A 1,000-recording paired study, speaker-separated fit and calibration sets, transfer panels, a long lecture, interruption test, deterministic score tables, confidence intervals and figures.
* A release artifact workflow with an isolated wheel check and no automatic publication.

### Compatibility and limits

* JSON schema 1.1 extends existing result fields. Existing transcripts remain readable. New optional measurements are absent in older jobs. The local web service is still a single-user application.
* CLI configuration ignores stored upload consent. Only Hybrid may send disputed audio, after explicit consent and with a per-file limit. The Python function never enables Hybrid.
* Time quotes are hardware-dependent. The English score profile can fail on other domains. See [the 0.2 study](docs/RESULTS-02.md) before choosing a mode. No accuracy ranking is promised by a mode name.
* New research dependencies are optional. The downloadable source and wheel omit model weights and private research data.

## 0.1.0 · 2026-12-13

First local release with Whisper and Parakeet, time-aware disagreement alignment, speaker grouping, resumable CLI and browser jobs, optional cloud verification and six exports. See [the original measurements](docs/RESULTS.md).
