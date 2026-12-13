# Changelog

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
