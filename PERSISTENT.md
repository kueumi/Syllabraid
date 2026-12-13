# Syllabraid engineering record

## 2026-12-13 · baseline 73337b5

Preserve the local GUI, CLI, consent boundary, verbatim evidence and checkpointed pipeline. Build an auditable CPU accuracy/cost frontier, a reusable library and a reproducible release. No uploads, paid verification, publication or synthetic community signals. The release must stand on independently useful engineering.

Audit of 0.1.0 found an uncalibrated linear retry threshold, no local compute ceiling, pair-specific estimates from only 80 clips, and no stable public Python entry point. On 40 clean clips Base English / Parakeet / pair / Turbo made 44 / 24 / 25 / 16 word errors. A second decoder is not a free improvement. Read docs/METHOD.md, docs/BENCHMARKS.md and docs/RESULTS.md for that version. Audio is cached as PCM, Silero finds adaptive windows, two decoders feed a time-aware DP, disputed arcs and optional Astra votes are stored before speaker grouping and cue assembly.

## 0.2 study plan, fixed before reading new outcomes

On the four-core CPU, cache Tiny greedy and Parakeet int8 outputs once for counterfactual routing. Pilot on development data. Separate development speakers for fitting and reliability calibration. Lock before scoring held-out outputs. Target 400 fresh test-clean and 600 test-other clips. Exclude the first two 0.1 ranks per clean speaker including assembled dialogue inputs, demo and repeated normalized sentences. Include natural, 15 and 5 dB conditions. Test-clean speakers already appeared in 0.1, test-other is new. Record one-thread latency, CPU time and peak worker RSS. No claims on unmeasured hardware.

Proposed objective minimize expected word edits plus compute price times predicted CPU seconds. Compare one-shot acoustic routing, confidence-triggered escalation and full re-decoding. Fit word and window error probabilities, measure calibration and error discovery. Preserve negative results. Use pinned 0.1 records for external baseline context, never mix denominators. Upcoming work includes fitting, replay studies, API/CLI/UI integration, tests, docs and packaging.

Study input prepared via python -m benchmarks.panel /tmp/LibriSpeech > runs/panel.jsonl, then benchmarks.capture with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 and four shards. Pilot on 85 training clips found 330 Tiny vs 102 Parakeet errors. Estimated cost slopes differed sharply, Tiny had a larger fixed cost and Parakeet was especially attractive on short windows. Fit costs on all development examples instead of hard-coding the crossover. Cache outputs privately, freeze models before inspecting the test portion.
