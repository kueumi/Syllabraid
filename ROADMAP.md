# Roadmap and contributor plan

## Release candidate validation

* Test installation from a clean Windows 11 account and macOS on Apple Silicon. Record the exact OS, Python, driver, CPU threads and expected download sizes. Check an RTX 5070 Ti for Turbo FP16, sustained throughput, VRAM, driver failures and CPU fallback. A CI configuration is not hardware evidence.
* Ask volunteer students, accessibility reviewers and researchers to run the public sample without uploading personal recordings. Observe time to first successful caption export and where installation or review gets confusing. Add keyboard-only and screen-reader checks on each desktop.
* Before public release, review package contents, software notices, example transcripts and integrity hashes. Test a signed installer on clean machines before promising a native installation experience.

## Immediate proofreading research

1. Use the [pilot protocol](study/README.md) after appropriate consent and authorization. Time the entire task and estimate replay, transition and typing costs. A measured overhead above about 1.45 seconds per transition could reverse the nominal advantage over the matched cue comparator in the 5% simulation.
2. Freeze a confirmation study with fresh full lectures, podcasts, spontaneous multilingual dialogue and stronger standalone models. Manually adjudicate omissions, technical terms and boundary errors. Compare transcript-only scheduling, waveform features and raw uncertainty using identical context.
3. Validate accessibility using screen readers and keyboard-only navigation with volunteers. Ask independent developers to try the standalone import API on their own locally retained outputs after publication is authorized. Keep participant data out of issues and Git.

## Longer-term ASR priorities

1. Compare Direct 75 with standalone Parakeet and beam-five Turbo on new long-form material using independent reference transcripts. Split by recording, course and speaker before tuning. Repeat on an idle CPU. Profile warm and cold work separately and measure real end-to-end energy where possible.
2. Test cost personalization with held-aside local timing probes. Preserve a fixed model revision and evaluate calibration drift under different CPU thread counts. Add profiles only with demonstrable benefit over a duration-only schedule.
3. Validate the listening queue against actual correction time and final residual errors in a consented reviewer study. Add manually aligned deletion and timing references, mathematical terminology precision and recall, and naturally overlapping conversation with speaker references. Report worse outcomes.
4. Extend route profiles to a second language only after collecting speaker-separated fit, calibration and fresh test sets. Present low-support domains as uncalibrated. Keep the stronger single-engine option easy to use.

## Community work after authorization to publish

* Start with a short offline lecture-review demonstration, a reproducible result with limitations and a minimal Python integration. Share with communities that permit project announcements. Ask for one specific test per audience. No automatic data collection or outreach.
* Offer bounded first contributions, such as a glossary for an open course, an adapter contract test, a screen-reader check or a documented negative benchmark. Include source and licensing requirements. Pair experienced reviewers with contributors who want to reproduce the CPU study.
* Review issues weekly while active. Track independently reproduced runs, useful bug reports, successful offline installs and maintained integrations. Publish decisions and failed comparisons in release notes. Avoid incentives for stars or testimonials and never imply endorsement.
* Assess application to open-source support programs against their current published requirements only after the project has real maintenance activity and independent users. No acceptance or eligibility is assumed.
