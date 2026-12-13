# Syllabraid 0.2 · what the experiments support

**Standalone Parakeet was the accuracy leader on the main English panel.** Direct acoustic routing improved on a duration-only allocation at similar measured cost. The earlier two-pass strategy was both slower and less accurate than running Parakeet alone here. For lecture review the most useful change was separating listening priorities from the decision to run a second model.

[Complete tables and intervals](TABLES.md) · [Reproduction and definitions](STUDY.md) · [Algorithm](ADAPTIVE.md) · [Numerical records](../benchmarks/results-v02)

## English read speech

1,000 held-out LibriSpeech utterances from 73 speakers contained 19,365 words and 1.998 hours of audio. Test-clean and test-other were combined with natural, 15 dB and 5 dB conditions. Each utterance appears in one condition. The profile was fit on 240 separate utterances and calibrated on 160 more. The test groups share no speakers with the fit or calibration groups. Some test-clean speakers were heard in earlier work on different clips.

Each test utterance was decoded once by each recognizer. The study replays policies over the same evidence, allocating across the 1,000 utterances as if they were windows of one job. Reported CPU time sums the measured calls selected by each policy. This isolates the decisions and omits VAD, bookkeeping and cold startup. It is **not** a measurement of 1,000 independent app jobs.

![Tradeoff between measured CPU seconds per hour and normalized WER](cost.svg)

| Matched comparison | Word error difference, percentage points | Relative process CPU change |
|---|---:|---:|
| Direct 75 vs Parakeet | +1.52 [0.94, 2.19] | −11.54% [−15.34, −8.14] |
| Direct 75 vs Tiny | −13.01 [−14.59, −11.49] | +44.73% [37.47, 52.14] |
| Direct 50 vs duration-only | −1.16 [−2.10, −0.25] | +0.78% [−2.75, 4.50] |
| Direct 50 vs reserving all extra work for retries | −2.50 [−3.22, −1.83] | −6.22% [−9.38, −2.95] |
| Always pair vs Parakeet | +0.92 [0.65, 1.23] | +61.12% [57.14, 65.33] |
| Minimum vs Tiny | −1.00 [−1.29, −0.73] | −4.61% [−6.04, −3.27] |

Brackets give paired 95% speaker bootstrap intervals, stratified by source and conditional on the frozen assignments. Negative changes favor the first policy. Direct 75 was the primary setting. The other comparisons, including the minimum-cost contrast inspected after scoring, are exploratory. No correction for multiple comparisons. Differences use unrounded inputs.

* **Direct 75** chose Parakeet for 906 clips. It made 1,649 word edits, compared with 1,355 for all Parakeet. It does not establish equivalent accuracy. It used 45.10% less CPU than Always pair but made 115 more errors. The interval for their WER difference includes zero.
* **Direct 50** made 224 fewer edits than duration-only (1,986 vs 2,210), at 1,988.6 vs 1,973.2 CPU seconds. Giving half the additional budget to post-decode checks made 2,023 errors. This difference is inconclusive. Waiting until after the first pass to spend all extra work made 2,470 errors. Rechecks pay twice for a window where direct assignment pays once.
* **Minimum** chose Parakeet for 186 short clips when its quoted price was below Tiny's. It made 193 fewer errors than all Tiny while also using less CPU. This is a measured win against a weak baseline. It still had 20.53% WER.
* **Noise and job size matter.** Direct 75 matched all-Parakeet WER in each artificially noisy cell. Its remaining deficit was on unmodified clips. The risk is that the gain estimator rewards broad noise indicators and misses difficult natural speech. In single-window blocks effort 0.75 could never afford a positive-cost indivisible upgrade. WER was 20.53% in blocks of one, 9.71% in blocks of eight and 8.55% in blocks of 32. Choose an explicit model for short clips.
* **The CPU quote drifted.** Direct 75 quoted 1,350.0 decoder CPU seconds and consumed 2,265.7. Its purpose is relative allocation. It cannot enforce elapsed time. The busy host, thread scheduling and changes in operating conditions are confounds. Validate on an idle target computer before planning capacity.

The 0.1 comparison in this study holds Tiny greedy and Parakeet outputs fixed and replays the old trigger or unconditional span selector. Always pair made 1,534 edits, Legacy trigger 1,587. The 0.1 **default** used a different primary. The [earlier 40-clip trial](RESULTS.md) cannot be subtracted from the new WER as a version improvement.

### Whisper Large v3 Turbo

A preselected subset of 18 test clips (339 words) covered the six source and noise cells. Turbo made 17 errors (5.01%), Parakeet 15 (4.42%), Tiny 66 (19.47%). Direct 75 assigned all 18 to Parakeet. Turbo took 871.5 process CPU seconds on this host vs 44.4 for Parakeet. The sample is too small for a model ranking and says little about GPU speed. Turbo previously won on a different clean subset. No complete 1,000-clip Turbo or non-Turbo Large v3 result is available.

## Which passages deserve attention?

![Calibration error before and after fitting, by recognizer and unit](confidence.svg)

* For Parakeet, emitted word ECE fell from 1.28% to 0.48%. For Tiny it rose from 1.33% to 6.70% even though Brier loss improved from 0.0979 to 0.0923. The model can help rank errors while overestimating their probability. Readers should treat the fitted values as estimates tied to this domain.
* Direct 75 window ECE fell from 6.72% to 4.69%. Word ECE was essentially flat at 1.30% raw vs 1.31% fitted. At a fitted error threshold of 20%, precision was 40.9% and recall 72.7% for emitted words. Most alerts were false positives. The highest-risk tenth contained 66.0% of emitted word errors, compared with 64.0% using raw uncertainty.
* At 10% listening time on whole input clips, fitted summed risk exposed 38.9% of Direct 75 word edits vs 39.2% with summed raw uncertainty. For Parakeet the comparison was 43.3% vs 43.8%. Concentrating review can be useful even though fitting did not improve every ranking. No human correction-time savings were measured.

## Transfer beyond read English

Each row below uses independent recordings within the indicated panel. The model pair uses Tiny and Parakeet throughout. The legacy trigger applies the old selective policy to those same candidates.

| Panel | Clips | Reference words | Tiny | Parakeet | Direct 75 | Legacy trigger | Always pair |
|---|---:|---:|---:|---:|---:|---:|---:|
| AMI distant microphone | 22 | 291 | 59.45% | **32.30%** | 39.86% | 33.68% | 33.68% |
| Earnings-22 | 24 | 644 | 20.34% | 13.98% | 15.22% | **12.89%** | 13.98% |
| FLEURS French | 30 | 751 | 56.32% | **9.05%** | — | — | 9.45% |
| FLEURS Spanish | 30 | 810 | 18.15% | **3.46%** | — | — | 4.32% |

The 22 AMI turns came from four participants, including possible far-field interference. Adaptive made 116 errors in 44.0 process CPU seconds. Parakeet made 94 in 46.4 seconds. The duration-only rule also beat acoustic routing at half effort, 118 versus 127 errors. The audiobook-trained estimator did not generalize well here. Direct 75 window ECE went from 15.42% raw to 21.23% fitted.

Across three financial calls, Direct 75 made 98 errors while Parakeet made 90. Here the old retry rule made 83 errors. Its 144.2 CPU seconds exceeded Parakeet's 117.5. The fitted window ECE for Direct 75 rose from roughly 8.5% to 25%. No accent-specific identity or score can be inferred from this sample.

For the 60 fresh multilingual recordings, Parakeet made 96 errors in 1,561 words and the mixed pair made 106. Tiny performed particularly poorly on this small French subset. Language was supplied to Whisper. Adaptive is disabled outside English. These panels are too small and clustered to support population rankings.

## Long-form linear algebra

The [MIT OCW lecture](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/resources/lecture-1-the-geometry-of-linear-equations/) supplied 39 minutes 21 seconds between first and last caption times. With adaptive VAD there were 152 core windows. Direct 75 chose Parakeet for 126 and Tiny for 26. No rechecks. Against 4,910 caption words it made 524 word edits (10.67%) and 1,830 character edits in 23,900 characters (7.66%). These are comparisons against captions, which can be edited and can differ from verbatim speech.

The end-to-end run took 1,414.38 wall seconds (RTF 0.599), 762.31 process CPU seconds and 2.04 GiB peak sampled RSS. Decoder wall time was 1,382.14 seconds. The quote was 414.19 of a 414.51 CPU-second ceiling. **The quote materially underestimated the observed workload.** It models warm decoder calls on a small development panel. The complete run includes model loading, I/O and contention. Treat effort as a relative scheduling control. It cannot guarantee elapsed time or actual CPU consumption.

The [review glossary](../examples/linear-algebra.txt) did not alter the words. Captions and output contained five occurrences each of “linear algebra” and two each of “dot product”. The output had 44 occurrences of “matrix” versus 43 in captions, and 11 of “linear combination” versus 12. An exact frequency match can conceal errors. See the [term counts](../benchmarks/results-v02/lecture.json).

### Failed lecture routing, revised review policy

Parakeet and Tiny controls used the exact same 152 windows, with missing decodes run once. Reassembly of the Adaptive words and timestamps matched the original. **Tiny achieved the best caption agreement** with 490 word edits (9.98%) and 1,650 character edits. Parakeet made 505 (10.29%) and 1,790. The routed transcript made 524 (10.67%) and 1,830. A routing predictor trained on audiobooks cannot be assumed to select the right recognizer for a mathematical lecture.

The next experiment held each transcript fixed and allocated 120 seconds of cue time. The table counts flagged-as-incorrect **emitted words inside the chosen cues**, from reference alignment. A pure deletion has no emitted index. These are opportunities to locate errors. A mismatch can also be an issue with the captions.

| Transcript | Emitted errors | In chronological order | Raw uncertainty | Fitted risk plus warning bonuses | Fitted risk alone |
|---|---:|---:|---:|---:|---:|
| Tiny | 401 | 14 | 65 | 74 | **88** |
| Parakeet | 453 | 17 | 76 | 65 | **79** |
| Adaptive | 465 | 18 | 63 | 60 | **81** |

The general warning bonus counted some uncertainties twice and favored many short flagged cues. On the routed transcript it surfaced 60 errors across 63 cues. Ranking the sum of estimated errors without the bonus surfaced 81 in 44 cues (119.84 seconds). We removed that bonus when fitted scores exist. All warning marks remain visible. This change and the addition of fitted review in single-model Fast were **informed by this lecture**, so this result is exploratory. It requires independent validation on other lectures. It changed no decoded words or frozen benchmark assignments. [Full control measurements](../benchmarks/results-v02/controls.json)

For a single recognizer with fitted risk, choose Fast, English, CPU int8, Tiny or Parakeet, and leave noise reduction off. Choose a model using a sample from your own course before processing many hours. For the route comparison, use the original defaults described in [the protocol](STUDY.md).

## Recovery trial

The synthetic one-hour file contained only twelve copies of the 5.855-second public demo separated by silence. With Adaptive effort zero, the job was deliberately interrupted before decode four. Resume reused all three completed decodes. All twelve five-minute blocks contained words, the output timestamps were monotone and no word midpoint landed in the inserted silence. The WAV cache used 115,200,044 bytes. The run took 85.51 wall seconds and 48.06 CPU seconds with peak RSS of 481.4 MiB. This is a storage and interruption check. It does not measure sustained hour-long lecture speed, general hallucination rate or high-density overlap.

## Limits

Only Linux x86-64 CPU was available. All software and model costs in these experiments were zero. No paid verification, native desktop installer, GPU, Apple or Windows measurements. No manual timing or speaker labels for the new lecture. See [the earlier report](RESULTS.md) for the limited forced-alignment and constructed dialogue trials. Neither study establishes universal improvements, a human correction-time advantage, or performance equivalent to expensive hosted models.

The evaluation split has now been inspected. New hypotheses need fresh held-out material. See [the study protocol](STUDY.md) and [the contribution plan](../ROADMAP.md).
