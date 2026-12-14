# Syllabraid engineering record

## 2026-12-13 · baseline 73337b5

Preserve the local GUI, CLI, consent boundary, verbatim evidence and checkpointed pipeline. Build an auditable CPU accuracy/cost frontier, a reusable library and a reproducible release. No uploads, paid verification, publication or synthetic community signals. The release must stand on independently useful engineering.

Audit of 0.1.0 found an uncalibrated linear retry threshold, no local compute ceiling, pair-specific estimates from only 80 clips, and no stable public Python entry point. On 40 clean clips Base English / Parakeet / pair / Turbo made 44 / 24 / 25 / 16 word errors. A second decoder is not a free improvement. Read docs/METHOD.md, docs/BENCHMARKS.md and docs/RESULTS.md for that version. Audio is cached as PCM, Silero finds adaptive windows, two decoders feed a time-aware DP, disputed arcs and optional Astra votes are stored before speaker grouping and cue assembly.

## 0.2 study plan, fixed before reading new outcomes

On the four-core CPU, cache Tiny greedy and Parakeet int8 outputs once for counterfactual routing. Pilot on development data. Separate development speakers for fitting and reliability calibration. Lock before scoring held-out outputs. Target 400 fresh test-clean and 600 test-other clips. Exclude the first two 0.1 ranks per clean speaker including assembled dialogue inputs, demo and repeated normalized sentences. Include natural, 15 and 5 dB conditions. Test-clean speakers already appeared in 0.1, test-other is new. Record one-thread latency, CPU time and peak worker RSS. No claims on unmeasured hardware.

Proposed objective minimize expected word edits plus compute price times predicted CPU seconds. Compare one-shot acoustic routing, confidence-triggered escalation and full re-decoding. Fit word and window error probabilities, measure calibration and error discovery. Preserve negative results. Use pinned 0.1 records for external baseline context, never mix denominators. Upcoming work includes fitting, replay studies, API/CLI/UI integration, tests, docs and packaging.

Study input prepared via python -m benchmarks.panel data/LibriSpeech > runs/panel.jsonl, then benchmarks.capture with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 and four shards. Pilot on 85 training clips found 330 Tiny vs 102 Parakeet errors. Estimated cost slopes differed sharply, Tiny had a larger fixed cost and Parakeet was especially attractive on short windows. Fit costs on all development examples instead of hard-coding the crossover. Cache outputs privately, freeze models before inspecting the test portion.

### Profile freeze

240 fit clips from 44 speakers and 160 calibration clips from 29 other speakers. Paired Tiny (greedy) / Parakeet train labels use exact normalized edit alignment. Fit regularized logistic features and Platt logits, and ridge estimates for gain in edits per audio second and residual benefit. Use NNLS for nonnegative CPU cost (intercept plus duration times slope). For fraction f, the budget is sum of the cheaper costs + f times the gap to all Parakeet. Modified density greedy maximizes predicted avoided edits under this budget. A reserve can purchase full-price retries. Primary comparison at f=.75 and reserve=0. Also report .50 versus a duration-only rule and a 50% or 100% reserve. A rerun retains the Parakeet sequence with aligned Tiny alternatives. The cost ceiling applies to predictions only. Estimate corpus routing by treating recordings as indivisible windows in a single batch.

Calibration (not held out) gave 952 Tiny, 207 Parakeet, 238 direct 75%, 337 direct 50% and 409 duration-only 50% errors. At half budget, all-post-decode escalation made 400 errors. Full 0.1-style reconciliation on this model pair made 249. Freeze before opening any held-out scores. Additional Turbo panel takes the first three test entries within each source/noise cell. Preserve all outcomes. Rebuild via python -m benchmarks.learn runs. Initial profile SHA-256 follows.
d2a55d42755156fb7fca9b6d4eca805da62ff4ed5978ac9884285f825a178bd3  syllabraid/router.json

### Adaptive engine and Python API

Implemented as an opt-in fifth mode. It pins CPU int8 Tiny + Parakeet for English. Direct routing uses features before inference. Optional rescue pays full expert cost, retains its entire prediction, and exposes DP disputes. Progress and stage checkpoints survive interruption. The allocation fingerprint covers settings, windows and frozen coefficients. Calibrated emitted error scores and window risks are separate from raw confidence. Explicit review warnings at p ≥ .20 represent four times the loss for missing an error versus a false alarm. The learning and test replay code does not use this threshold to change words.

The offline Python entry point accepts explicit decoder objects, a reconciler and cooperative cancellation. It removes temporary media on return. CLI and GUI retain durable jobs. A time-limited cue queue and a separate term/alias index focus listening without rewriting speech. A 39-minute MIT OCW lecture and a 22-turn AMI sample are separate transfer checks. Model weights and reference transcripts remain outside Git.

The first expanded test run passed 65 tests and caught one stale monkeypatch after moving VAD imports out of library startup. The test now patches the underlying VAD call, retaining continuity assertions. Retest, full GUI exercise and final held-out scoring still pending.

### External checks and secondary analyses, before full test replay

AMI SDM, 22 turns of 2–18 s from the first test shard, 291 reference words. Frozen Direct 75 made 116 errors (44.0 CPU s), Parakeet 94 (46.4 CPU s), Tiny 173 (40.7 CPU s) and Always pair 98 (87.1 CPU s). Direct 75 segment ECE worsened from 15.42% raw to 21.23% fitted. These estimates are not universal. No refit on transfer data. Use standalone Parakeet as an important control on meeting speech. See benchmarks/transfer.py.

Run an additional 30 French and 30 Spanish FLEURS clips per the test TSV ordering after the ten used in 0.1. Also add eight fresh segments per Earnings-22 call skipping the previous four. Keep adaptive disabled for non-English. In the main study also report job-size sensitivity for 1, 8 and 32 windows, as well as a fixed 10% listening-time simulation comparing raw and fitted emitted risk to uninformed review. This simulation is separate from UI cue scheduling. Score 95% paired (speaker, source) intervals at the frozen choices. The 0.1 trigger here sees greedy Tiny and the same Parakeet model, not the 0.1 default decoder.

### GUI and library milestone

Added protocol examples and docs/API.md, a glossary reader and term jumps, model-choice inspector, calibrated word hints, review playback, arrow-key word navigation and keyboard save/cancel. Chromium on Linux passed the full sample path on both engines with mobile width checks. The first two browser scripts caught test assumptions about a duplicate hidden queue label and model values after reload. Scope selectors to visible cues and explicitly set model preferences. The refreshed queue label after saving was also separately tested. Short single-window jobs cannot take fractional upgrades.

Timing-sensitive resources on this CPU are constrained by overlapping trials. Record measured wall time and process CPU time separately. The extra 24 call segments and 60 multilingual clips have no identifier overlap with previous panels. Numeric exports only. The held-out 1,000 recording job is still running.

### Measurement pipeline

Implemented benchmarks.study, transfer checks, the listening simulation, paired speaker bootstrap intervals and reproducible SVG plots. All twelve local research archives and metadata files matched benchmarks/data.sha256. Ran the real Linux Chromium smoke test and numerical unit tests. External resources are not bundled. See docs/ADAPTIVE.md for calculations and docs/STUDY.md for exact commands. The 24 fresh Earnings-22 segments contain 644 reference words. Tiny, Parakeet, Direct 75, the legacy trigger and Always pair made 131, 90, 98, 83 and 90 errors respectively. Fitted window ECE was worse than the raw product on that transfer sample. The older trigger deserves to stay available. No changes to frozen weights. The new study's test panel, lecture controls and multilingual extension are still processing.

### Long-form checks

MIT lecture trial completed. 2,361.099 seconds of captioned audio, 152 windows, 126 Parakeet selections and 26 Tiny. 524 / 4,910 word edits against captions, 1,830 / 23,900 character edits. Wall 1,414.38 seconds under shared load, 762.31 process CPU seconds, peak 2,192,650,240 bytes. The warm routing quote of 414.19 seconds did not predict total CPU consumption well. Added actual decoder CPU and wall time to the API/UI for future jobs without changing routing. Controls and review simulation use the same exact words. The controls also apply the final 0.20 advisory warning that was added while the original long trial was running.

The synthetic sparse hour trial detected words in 12/12 separated sample blocks, with no word midpoints in added silence. Cancellation and recovery reused three stored decodes with unchanged mtimes. Duration 85.51 seconds under load, peak 504,807,424 bytes. This does not represent an hour of continuous transcription. Reproduce with python -m benchmarks.endurance. Timing figures come from a busy cloud CPU, never a GPU.

### Release infrastructure

The app now displays measured process CPU and wall seconds separately, including model loads. The final Chromium smoke run with the installed int8 models passed saving, playback, queue, glossary import, adaptive profile settings, old modes, keyboard shortcuts, export and mobile overflow checks. Numeric input digests were checked offline. Added CI review artifacts, a PR template, release notes and a roadmap. No action posts to a registry. Ordinary users can launch with the existing desktop scripts. The Python entry point always remains local. Preserved v0.1.0 ZIP and wheel separately.

### Frozen evaluation complete

All 1,400 paired decodes were captured, including 1,000 test recordings from 73 speakers and 19,365 test words. No fitted coefficient was changed after the freeze. The test replay treated clips as one resource allocation cohort. Direct 75 picked Parakeet 906 times. Direct 75 had 8.52% WER and used 11.54% less measured decoder CPU than Parakeet at 7.00%. Its WER penalty was 1.52 percentage points, 95% paired speaker interval 0.94–2.19. At half effort, direct acoustic routing achieved 10.26% versus 11.41% for duration-only, a 1.16 point reduction (0.25–2.10) at similar measured cost. Minimum also beat Tiny in CPU cost and errors in an exploratory contrast. Always pair had 7.92% WER and cost 61.12% more CPU than Parakeet. Reserving all extra time for retries underperformed direct routing. With one-window jobs the default budget degenerates to the minimum policy. Warm prices badly underestimated real CPU time. Tiny word ECE worsened from 1.33% to 6.70% despite better Brier score.

On a tiny 18-clip Turbo subset Parakeet made 15 edits, Turbo 17. No reliable general-purpose ranking. Parakeet beat the pair on both new FLEURS panels. See docs/RESULTS-02.md, docs/TABLES.md and benchmarks/results-v02. The new scripts regenerated matching metrics from the private run and packaged numeric evidence. No source transcripts, personal files, paid calls or remote publishing.

### Lecture finding and 0.2.0 decision

Full controls on the same lecture windows made 490 Tiny, 505 Parakeet and 524 Adaptive edits. No evidence for using adaptive routing to maximize accuracy on every course. The two-minute Adaptive queue surfaced 60 emitted errors with the warning bonus, 63 with raw uncertainty, 81 with fitted probabilities alone and 18 chronologically. The revised cue ranker uses the sum of fitted risks per second, leaving warning marks visible without the extra bonus. That change was informed by this example and requires new validation. Frozen ASR and the 1,000-clip measurements are unchanged. The held-out listening simulation showed a similar or slightly better raw queue compared with fitted scores. Do not claim a general human time saving.

Extended fitted review to Fast, English, CPU int8, Tiny or Parakeet, no denoising, so users can retain their best single engine. Added tests for the supported scope and a regression check for double-counting review warnings. A new control replay preserved the recorded errors, timings, ranking counts and raw scores, and added single-model review estimates. Final Linux Python 3.12 run with local weights passed 79 tests. Chromium exercised three modes, reading and editing cues, glossary import, time budgets, export, playback and small screens. No Windows, macOS, live cloud API or GPU test. Only source and Python wheel release artifacts. Do not claim a signed installer.

### Continue from here

1. Preserve the profile, release evidence and measurement scripts. Use fresh speakers, courses and noise patterns for new hypotheses. This release's held-out set is now a regression panel. Start with an idle-CPU timing refit and short-job budget behavior. Compare against Parakeet and Turbo before adding another model.
2. Investigate the weak Tiny word calibration, transfer failures and actual proofreading time. Validate alternative rankers on independent lectures using manually checked references. Include omissions, natural overlapping speakers and technical vocabulary.
3. Test the real Windows launcher on the target RTX 5070 Ti and verify macOS. Review licenses and private job storage before any future publication. No public launch or external outreach has been authorized.

From the repository root use uv sync --locked --all-extras, activate .venv, and follow docs/STUDY.md. Rebuild charts with OPENBLAS_NUM_THREADS=1 python -m benchmarks.study. For local tests, install tiny base.en parakeet speakers then run SYLLABRAID_REAL=1 pytest -q. The source in Git is sufficient for rebuilding the release using .github/workflows/package.yml. Detailed constraints and future community work are in ROADMAP.md.

## 0.3 · proofreading study

Continuing 2ee71d5. Aim to optimize limited human review time over model-agnostic intervals with shared context. Use 0.2 data for fitting and development only. The original MIT lecture influenced 0.2 and cannot be a fresh evaluation. See docs/PROTOCOL-03.md for a prospective freeze on 50 long-form sources. Plan to keep raw evidence private, train on old fixtures, freeze before scoring, compare exact and greedy methods, build an independent library plus a dedicated review UI, test and package. No publication, paid use or participant recruitment.

### 0.3 capture

Protocol freeze 0ff9cff. Selected 50 independent source IDs, 37 series/course/talk/call groups, 14,763.1835 seconds across TED-LIUM 18, Rev16 16, MIT OCW 12 and Earnings-22 4. Forty-seven excerpts run 300 seconds and three sources end earlier. All 50 waveforms have different hashes. Ten receive deterministic 10 dB white noise. Use only the whisper_subset podcast configuration. The remaining 14 Rev episodes have documented audio/label mismatches. Private paired Tiny / Parakeet CPU int8 inference began after that commit, with four workers using one thread each. Do not read test outputs during development. benchmarks/proof/prepare.py verifies the pinned source digests. Only numeric evidence may ship. Calibration and optimization prototyping use 0.2 material.

### Portable scorer and solver

The library imports timed words, subtitle cues and CSV without ASR dependencies. Fit on the 1,000 previously studied 0.2 test clips (38,897 anchors), calibrate on the other 400 formerly fit/cal clips (17,449 anchors), pooled across Tiny and Parakeet. Mean deletions per positive fitting anchor 1.30095. Use python -m benchmarks.proof.learn runs to reproduce from the previous capture. Three ridge logistic heads use confidence, timing, context and optional WAV features. The planner solves nonnegative additive reward under a union of monotone 100 ms intervals and automatically uses density greedy above eight million cells. Checked exact solutions against exhaustive subset enumeration on 300 randomized instances. 21 portable tests pass, including 7,200 positions. No inspection of new evaluation outputs yet.

### Scoring freeze

The scorer and bootstrap report are frozen before opening any independent hypothesis or recall result. Prefix selection minimizes the sum of both distances, tie-breaking toward mean output length. A strict sensitivity counts internal alphabetic substitutions of length above one without common nonspeech tokens. Ten seeded random orders per transcript. The 0.2 common control ranks padded cues and charges marginal union time with its single-cue safeguard. Separately retain unmodified 0.2. Report both micro and mean-of-sources recall and 10,000 paired cluster bootstrap draws. Tests cover the shared prefix, deletions and all methods on an invented transcript. No parameter selection on this evaluation panel.

### Local editor and sample

Frozen scoring commit 00f84d2. Added a model-free 88.345 s demo built from LibriSpeech dev-clean 1272-128104-0000 through 0007. The draft is actual English Tiny output. Four demo aliases are supplied explicitly and are excluded from the study. Import timed captions or JSON/CSV plus media as local jobs. The dedicated editor reads original evidence, persists progress with cue edits, charges skips, supports manual corrections and optional explicit term feedback. No cloud call. Browser checks exercised automatic playback, manual replay controls, keyboard input, edits, reload, TXT export and mobile import. Previous Fast, Adaptive and Maximum Offline flows passed. First complete Linux test run passed 105 tests. Re-run after final packaging. Added stale revision handling to both editors.

### Delivery split

The main package now embeds the portable library and CLI. A separate 24 KiB Python wheel built from syllabraid_proof/ has no runtime dependencies. Verified the standalone wheel outside the checkout, including scoring all 198 demo words and returning four clips in a ten-second queue without NumPy, the app or any ASR package. Install these overlapping distributions in separate environments. See syllabraid_proof/README.md for supported import shapes, feedback, scheduling semantics and failure behavior.

### Negative development pilot

On the 200-word demo reference, Tiny made 22 aligned edits, a full 88.345 s Parakeet decode made 7, and blindly splicing midpoint-aligned Parakeet predictions from four short review clips plus 1 s each side (18 s of ASR input) made 27. The initial selective run used 4.96 warm decoder CPU seconds vs 30.99 for full decoding, with 21.04 seconds load and warm-up. No automatic word replacement will ship. Inspect bounded-context splicing as an explicitly post hoc development diagnostic. The pilot is unrelated to the locked panel.

### Post hoc diagnosis and human validation kit

With 1 s padding the 59.1 s clip lost eight draft words and returned zero in-range rival words, costing six additional edits. Bracketing replacements with time-compatible equal words accepted two of four clips and reduced errors to 20. With 2 s pads midpoint splicing made 18 errors and anchored splicing 17, versus 22 initially and 7 for full Parakeet. Exploratory demo only. Keep the negative result and never promote splicing from this pilot. To reproduce run benchmarks.proof.secondary then benchmarks.proof.boundaries as modules.

Prepared study/ consent, facilitator protocol, questionnaire, counterbalancing and a blank CSV. Built two local LibriSpeech task pairs in runs/v3/trial using benchmarks.proof.trial. Same draft and timings in ordinary and assisted variants. A neutral import option avoids accidental first-clip exposure. References require blinded adjudication. No recruiting, participants or human outcomes.

### Frozen result and reference audit

Completed all 100 decodes from 50 sources. The locked 5% endpoint gave 19.15% vs 14.44% mean recall, +4.71 points (95% cluster CI +3.27 to +6.39). Versus fitted greedy +3.51 points. The direct comparison with unpadded 0.2 was inconclusive (+0.96, −0.75 to +3.00). Its pooled count was actually higher. Exact raw and no-audio variants are competitive. Do not claim a human efficiency result or tune this release on these recordings.

Investigation of very high WER found an extraction error in the timed Earnings-22 references. Using only rows with a timestamp silently omitted 10, 63, 581 and 0 untimed words before each cutoff. In particular 4372696 lost most of its reference. Preserve the full original numeric records and tables. Before any rescoring, define a second, explicitly post hoc analysis across all four calls using every row through the row before the first time at or past 300 s. Also report all 46 noncall sources. Do not change audio, ASR output, optimization, labels, weights, other source selection or other protocol choices. Compare both analyses in the release.

### Reference sensitivity and reviewer effort

Post hoc contiguous call references restored 654 rows. The complete corrected panel has 39,297 reference words per recognizer. At 5% playback 0.3 reaches 19.28% mean recall versus 14.45% for 0.2 with equal context (+4.84 points, paired 95% CI +3.40 to +6.52). All noncall sources alone yield +4.98 points. Unmodified 0.2 is 18.30%, with more pooled edits than 0.3 (2,031 vs 1,950) but lower anchor precision. The original evidence remains unchanged. The exact scheduler beats its greedy approximation on average. Raw exact and the no-audio profile are competitive, so the data do not establish added value from acoustic features. Omission risk substantially underpredicts errors. At 5%, 760 separate starts vs 418 for common-context cues can reverse yield at about 1.45 s of additional overhead per clip. No measured human savings. See docs/PROOF-EFFORT.md and docs/PROOF-REPAIRED.md. A development replay on the same 39-minute MIT lecture gives 100 emitted errors in 58 clips (greedy 87 in 77) vs 81 in the earlier unpadded cue queue. This is training-history material only.

Next steps are actual consented timing, checking the value of deliberate context, better omission references, confirming against higher-capacity recognizers and independent full recordings, evaluating lightweight text-only transfer and testing clean Windows, macOS and GPU installations. Freeze any new algorithm before obtaining new material. Do not use the 0.3 panel as future held-out evidence.

### Release verification · 0.3.0

From the activated checkout run uv sync --locked --all-extras, then SYLLABRAID_REAL=1 pytest -q, ruff check . and ruff format --check . with the indicated models installed. Latest Linux x86-64 Python 3.12.14 run passed 108 tests and both Playwright workflows, including ordinary import without auto-opening review. Rebuilt all 0.2 and 0.3 generated reports with the recorded metrics, with no differences. Verified fresh installs for both alternative wheels, model-free demo on the main wheel, six exports and the standalone console entry point. No native Windows or macOS run, GPU, real cloud verification, assistive technology or human study. No payment, outreach or publication. Source and two alternative wheel builds only. The cloud service was configured for loopback with six local models. No user jobs needed for UI smoke tests.

Use docs/PROOF-RESULTS.md for conclusions, docs/PROOF-STUDY.md for replication, docs/PROOF-MATH.md for assumptions and proof, and syllabraid_proof/README.md for integration. Release artifacts are built outside the Git tree. The pilot kit is separate and requires informed consent, an appropriate review process and adjudicated references before use. Retain original numerical records and all caveats in subsequent comparisons.

## 0.4 release candidate

Started from verified clean 7f83388. Public beta preparation, standalone-first. See docs/PROTOCOL-04.md for the prospective four-source replication. No decoding or outcome review before this commit. Transcript-only default selected now because the 0.3 ablation showed no reliable acoustic gain and cheaper text scoring. Use old coefficients, no parameter tuning. Keep automatic fallback, explicit exact and greedy. Retain every negative result. No publication, payment, application submission or contact with testers authorized.

### 0.4 scheduler audit

Design frozen at 0212f64. Four independent source IDs prepared. Decode without reading reference strings or results. Rechecked the recurrence for ordered intervals and nonnegative values. New independent oracle enumerates arbitrary unit masks (including gap playback), checking 9,450 small cases and 200 larger seeded cases. Opt-in switch_seconds uses a fixed charge per merged clip including the first. Extend right endpoints by this cost during optimization then strip each merged block's tail. The hard cap applies to playback plus these charges. Overhead zero preserves existing semantics. No measured human benefit implied.

### Scoring freeze

Synthetic 120 s replay passed independent label, budget, reference completeness and pairing checks. Freeze full-recording scoring and technical lexicon in this commit, before looking at measured outputs. Capture still running. Separate reference-free scheduling from evaluation. Report only source-level numerical measurements.

### Proof-first workflow

Import Whisper JSON/JSONL, whisper.cpp cue offsets, captions, CSV and text without a decoder. Untimed input returns line prompts only. The editor uses transcript-only estimates and cached queues keyed by library version and atomic transcript revision. Import with no audio returns a transient checklist, with no saved job. Optional start costs, glossary and English estimate controls. New Chromium checks passed on Linux for the immediate demo, plain and timed checklists, glossary display, playback, edited TXT, resume and mobile imports, followed by all three local ASR smoke paths. Existing tests needed the ordinary playback checkbox selected *after* pairing an audio file.

### Packaging and pilot

7a623b3 separated formerly overlapping wheel ownership and locked metadata. Before release, run python tools/build_release.py dist/rc twice internally, uvx twine check --strict on its outputs, and python tools/check_install.py dist/rc. Initial clean build and installation checks passed on Linux 3.12, including standalone operation after app removal. Verified exact demo PCM and references and identical pilot draft words against dev-clean via tools.check_audio. Consent, concealed sequences, independent clock with exclusive observer categories, paired analysis and capped timing are in study/. The Chromium harness loaded the timer HTML in memory due to managed file navigation restrictions. Synthetic checks only, no recruitment or human evidence. Kit still requires ethics determination and reference adjudication.

### Full recordings completed

Used frozen 9d261d7 from a separate clean Git export, 2,426 decode windows and eight complete schedules over 16,924.28 s of unique material. Stored numbers only. Full interpretation in docs/RESULTS-04.md. Default text auto 13.22% versus lowest 10.27% mean edit recall at 5%, paired +2.95 points across four recordings. One lecture lost, mean change on two lectures −0.42 points. Fitted exact 19.35%, raw exact 19.72%, fitted greedy 11.64%. Only two of eight auto schedules used exact at 5%. No retuning. Experimental 2 s starts covered 13.05% versus 12.40% for truncated exact under the same cap. The CPU and memory costs rise sharply with the exact table size. Post hoc concentration diagnostic found one selected anchor credited with 78 missing words. Do not infer hearing all of them. All these recordings are now regression data.

Executed SYLLABRAID_REAL=1 pytest -q on Linux CPU with installed models, 121 passed. Regenerated earlier numeric reports and matched original files. Re-scored full replay with --reuse and matched the frozen records byte for byte. No Windows, macOS, GPU, hosted CI, paid service or human-study outcomes.

### Handoff · 0.4.0rc1

Local release candidate v0.4.0-rc.1. Read docs/RELEASE.md first. Both wheels share a version, with zero runtime dependencies in Proof. PyPI Simple and JSON lookups both returned 404 for both names on December 14 UTC. They are unreserved and may be unavailable. Source and dependency lock work without index publication. Workflows build and test only. Clean same-host dual builds, Twine validation, Linux offline installation and CLI+GUI examples passed. Local launch with Python already installed and wheel on disk took 3.13 seconds from fresh stdlib venv creation through the demo. Existing private service was idle before refresh, six models remained available, and a transient checklist succeeded.

Next priorities in order are owner-authorized public beta logistics and private reporting contact, native desktop and accessibility checks per docs/WINDOWS.md and docs/PLATFORMS.md, voluntary pilot only after appropriate review and reference checks, and independent timing-aware validation of exact raw and fitted schedules. Keep 0.4 results as regression data. Record actual integrator needs before expanding the engine. See docs/LAUNCH.md and docs/CODEX-FOR-OSS.md for unsent drafts. Do not assume adoption or apply based on local test evidence. No fees, paid API calls, publication, contact or participant recruitment.

## 2026-12-14 · public beta preparation after f51dc1b

Owner chose kueumi/Syllabraid, @kueumi and GitHub Issues/private advisories. Preparation only. No creation, publication, billing, outreach or applications authorized. Preserve the annotated private tag and all 34 ancestor commits. Keep earlier RC files separate.

The explicit quality option keeps the same grid objective and raises the GUI cell ceiling to 64 million on request. The default remains Auto. Unknown-language drafts now use heuristic weights. Pin English in the older research harnesses to preserve their intended analysis. Old review caches have separate names. The installed Whisper Tiny and Base lack yue despite a generic 100-code list. See docs/LANGUAGES.md for 37 short integration runs, 93 seconds of unique audio. All automatic Whisper calls returned the expected code. No language-quality inference.

An initial trace saw outbound attempts during local decoding. A 42-second idle ONNX Runtime 1.32.0 control reproduced them without media even after calling disable_telemetry_events. ORT_DISABLE_TELEMETRY=1 before imports prevented observed connections. Keep the early opt-out, verify on dependency changes and avoid a previously initialized runtime. Hybrid now also requires SYLLABRAID_ENABLE_CLOUD=1 plus BYOK and per-job consent, reconfirmed on resume. No paid requests tested.

## 2026-12-14 · distribution handoff

All 137 Linux tests passed with installed-model checks enabled. Chromium desktop and mobile-sized workflows, external Unicode edit and TXT export, exact schedule, demo, ASR and imports passed. Prior numerical reports regenerated identically. A clean no-index Proof wheel trial from Python venv creation to the example took 3.07 seconds. Both first-build wheel and sdist install checks passed, including independent uninstall, Twine strict metadata and six exports.

Use main at the annotated local tag v0.4.0-rc.1-public-beta. Preserve the old tag and do not distribute its older same-version builds. See SECURITY-AUDIT.md, LEGAL-INVENTORY.md, PRIVACY.md, docs/RELEASE.md, docs/WINDOWS.md, RELEASE_NOTES.md and docs/LAUNCH.md. The 42-second MP4 is an attachment, with captions in docs. The owner handoff keeps the bundle separate and includes post-build verification. Use tools/build_release.py and tools/check_install.py from a clean checkout to reproduce. Do not distribute locally downloaded datasets or speaker weights.

No public action authorized. Require owner approval, repository controls and a fresh package-name check at publication. Keep the local instance private and never supply an operator's cloud account to other people. Next work should start from actual reports, platform testing, optional integration requests and native-speaker feedback. No Windows, macOS, Blackwell, live paid or human correction-time result here.
