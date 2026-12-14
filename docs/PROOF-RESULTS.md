# How much can a short listening queue reveal?

**0.3 improves coverage at a fixed playback budget under matched context. A reduction in human editing time is still unproven.** The most convincing change is scheduling overlapping evidence together. The incremental case for a more elaborate uncertainty model is weak.

[Design freeze](PROTOCOL-03.md) · [Mathematics](PROOF-MATH.md) · [Reproduce](PROOF-STUDY.md) · [Original tables](PROOF-TABLES.md) · [Reference repair](PROOF-REPAIRED.md) · [Effort sensitivity](PROOF-EFFORT.md) · [Numerical data](../benchmarks/results-v03)

## The main test

We tested the opening five minutes of 47 recordings and three complete shorter recordings from **50 independent source IDs**. Total unique audio was 4 h 6 min 3 s. The panel covers 18 talks, 16 podcasts including interviews, 12 university lectures in mathematics and computer science, and four earnings calls. Ten sources have added noise. The trial sampled long-form sources, so it says little about the final hour of a lecture, topic changes or repeated speakers over a series.

Whisper Tiny and Parakeet each produced a transcript for every recording. The primary queue uses a **single** output plus audio. We counted reference edits whose complete padded evidence lay in the queue. We averaged recall for both models within each recording, then across recordings. The uncertainty intervals use 10,000 paired resamples of 37 independent grouping units, including whole courses and podcast series. These are simulation results against references, without human corrections.

The prespecified comparison at **5% playback** (usually 15 seconds per recording) used the earlier 0.2 cue scores with the same padding and shared context. The 0.3 queue achieved **19.15%** mean recall versus **14.44%**, a gain of **4.71 percentage points** (paired 95% interval **3.27 to 6.39**). It won on 40 recordings and lost on 10 after averaging models. Whisper Tiny gained 5.17 points [3.92, 6.57] and Parakeet gained 4.26 [2.10, 6.76]. Gains were largest for talks. The podcast estimate of +1.93 points [−0.86, 4.55] is inconclusive. The lecture group gained 2.85 points [1.37, 4.40] across just three courses.

![Frozen recall across five listening budgets](review.svg)

**Reference extraction failure.** Inspection of the original scores found WER above 200% on one call for both models. The timed reference extractor omitted 654 rows lacking timestamps on three calls, including 581 in that one. Aligning only the remaining reference made many spoken words look like insertions. We retained the [original 38,632-word results](PROOF-TABLES.md) and documented the planned repair in Git before rerunning it. The repaired reference includes all tokens before the first timestamp at or beyond five minutes for each call. No model or review schedule was refit. Both interpretations remain approximate at recording boundaries.

| Analysis at 5% | 0.3 | 0.2 with common context | Difference in points [paired 95% CI] |
|---|---:|---:|---:|
| Frozen, 50 sources | 19.15% | 14.44% | +4.71 [3.27, 6.39] |
| Restored call words, all 50 | 19.28% | 14.45% | +4.84 [3.40, 6.52] |
| All 46 noncall sources | 19.58% | 14.60% | +4.98 [3.44, 6.84] |

The latter two checks are post hoc. Differences use unrounded values. In the original run the timed or complete subset gained 4.06 points and the shared-prefix subset gained 5.12. Prefix selection can be biased by either recognizer. Caption omissions, number formatting, alignment ties and timing errors cannot be eliminated by statistical intervals. Edited captions can legitimately differ from the recording.

## Practical comparison using repaired references

The 39,297 normalized reference words are counted once for each recognizer. Tiny made 6,052 edits (15.40% WER) and Parakeet 4,907 (12.49%). These are starting transcripts. Changing which words are reviewed leaves the original ASR output untouched.

| Playback | Chronological | Lowest confidence | Fitted greedy | 0.2 common context | 0.2 as shipped | 0.3 exact | Oracle |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1% | 0.60% | 3.07% | 3.58% | 3.00% | 4.62% | 5.28% | 14.05% |
| 2% | 1.72% | 5.66% | 6.97% | 6.84% | 8.89% | 9.28% | 23.36% |
| 5% | 4.08% | 12.44% | 15.73% | 14.45% | 18.30% | 19.28% | 42.35% |
| 10% | 8.67% | 23.24% | 27.67% | 23.36% | 29.04% | 32.67% | 64.44% |
| 20% | 18.28% | 38.98% | 45.10% | 40.83% | 47.53% | 51.84% | 88.92% |

The original 0.2 control charges unpadded cues. A reviewer might need additional surrounding audio to understand them. It remains a meaningful practical comparator. At 5%, its direct difference from 0.3 is **inconclusive** under both the frozen analysis (+0.96 points [−0.75, 3.00]) and repaired analysis (+0.98 [−0.73, 3.03]). Its pooled count actually exceeds 0.3. Different recordings carry different numbers of errors, so pooled counts and the equally weighted mean can favor different methods. The primary control accounts for shared context and the original one does not. Neither contrast alone establishes a time saving.

| 5% method | Distinct edits across transcripts | Mean recall | Precision at selected positions | Residual WER if all covered edits vanished | Priority recall |
|---|---:|---:|---:|---:|---:|
| Chronological | 467 | 4.08% | 11.72% | 13.35% | 2.48% |
| Random, mean of 10 orders | 307.8 | 2.42% | 16.05% | 13.55% | 2.38% |
| Lowest confidence | 1,133 | 12.44% | 62.37% | 12.50% | 6.21% |
| Native confidence by cue | 1,533 | 14.25% | 34.61% | 11.99% | 7.97% |
| Disagreement first | 1,290 | 14.48% | 72.81% | 12.30% | 7.66% |
| 0.2 common context | 1,541 | 14.45% | 34.02% | 11.98% | 9.42% |
| 0.2 as shipped | 2,031 | 18.30% | 31.81% | 11.36% | 13.35% |
| Fitted greedy | 1,430 | 15.73% | 63.08% | 12.12% | 20.39% |
| Raw confidence with exact scheduling | 1,877 | 18.37% | 54.23% | 11.56% | 11.49% |
| 0.3 exact | 1,950 | 19.28% | 54.54% | 11.46% | 21.01% |
| Reference oracle | 4,199 | 42.35% | 88.28% | 8.60% | 36.96% |

**Most errors remain.** For 0.3 the pooled coverage is 1,950 / 10,959 = 17.79% [15.77, 20.31]. The average recording-level recall is 19.28%. The 11.46% residual WER is optimistic accounting under perfect correction, not observed human performance. Neither figure says how many reviewed mistakes a listener would hear, recognize or fix. A priority error is a fixed lexical proxy involving numbers, negation, units and domain terms. Meaning preservation was not judged by people.

## Which components earned their cost?

* **Shared context** increased mean recall over fitted density greedy by 3.55 points [2.40, 4.74] in the repaired run. It sacrificed some precision but covered more errors. The frozen difference was +3.51 [2.37, 4.71]. Median scheduling CPU per approximately five-minute transcript was 13.13 ms at 5% versus 2.24 ms for greedy. The frozen run spent about 11.49 CPU seconds on features plus scheduling across all 100 transcripts, around 0.23% of recorded ASR CPU. Very long jobs can exceed the exact solver's memory limit and use the greedy fallback.
* **Fitted features** gave an inconclusive +0.92 points [−0.46, 2.37] over exact scheduling of raw uncertainty. The no-audio version reached 20.00% and the emitted-only version 19.52%. No clear benefit was established for audio levels or deletion prediction. Median feature CPU was 20.93 ms without audio and 93.43 ms with audio. A timed transcript alone is a practical entry point.
* **Calibration** transferred unevenly. On repaired references, Tiny's emitted Brier loss fell from 0.0762 to 0.0698 but ten-bin expected calibration error rose from 3.08 to 3.27 points. Parakeet's Brier fell from 0.0559 to 0.0548 and calibration error fell from 3.17 to 2.36. Deletion probabilities averaged 0.95% versus 3.07% observed for Tiny, and 0.54% versus 2.03% for Parakeet. The queue reached 23.64% of emitted edits and only 6.84% of deletions. Deletion anchors are weak evidence for what actually happened in a gap. Strict internal substitution coverage was 18.93% vs 16.11% for equal-context 0.2 and 20.25% for its unpadded original.
* **Importance weighting** raised priority coverage to 27.43% and reduced mean all-error recall to 17.78%. The switch is optional. **Doubling disagreement weight** with two full transcripts reached 20.30%, a small exploratory improvement with the cost of an additional pass. It is not required by the independent library. The GUI can use existing dispute flags at a smaller bonus. The main analysis measures the frozen single-transcript initial plan, without interactive feedback.
* **Human overhead can reverse rankings.** In the repaired 5% replay, 0.3 used 760 starts for 1,475.4 seconds, fitted greedy 1,093 for 1,475.5 seconds and the 0.2 common-context control 418 for 1,431.6 seconds. Dividing covered events by playback plus a fixed cost per start, the 0.3 advantage over that control reverses near **1.45 seconds per start**. At a hypothetical two seconds the yields are 39.06 and 40.77 edits per modeled minute. These exclude typing, user decisions and replays. See [full sensitivity and intervals](PROOF-EFFORT.md). Measure overhead before optimizing it.

## Separate development experiments

The [earlier MIT lecture](RESULTS-02.md) influenced design. On its saved 39-minute Adaptive transcript, a two-minute 0.3 queue covered 100 emitted-word mismatches in 58 clips, versus 87 in 77 greedy clips, 81 with the original unpadded 0.2 queue and 18 in order. The exact solve used 0.68 CPU seconds after 0.44 for features. This historical case cannot demonstrate generalization.

On the 88-second [demo](DEMO.md), Whisper Tiny made 22 edits against 200 reference words. Parakeet on the whole recording made 7. Giving Parakeet four selected clips with one extra second on each side required only 18 seconds of ASR input and about 4.96 warm CPU seconds versus 30.99 for the full decode. Loading and warming the model cost another 21.04 CPU seconds. Blind midpoint-based replacement **worsened** the draft to 27 edits. In one clip eight draft words were removed and zero rival words landed inside the selected times, adding six errors.

A post hoc check required matching time-compatible words on both sides and abstained twice, yielding 20 edits. Increasing padding to two seconds on both sides used 26 seconds of ASR input and yielded 18 midpoint or 17 bracketed edits. These experiments used one familiar sample. The release does not automatically splice such text. [Initial measurements](../benchmarks/results-v03/secondary.json) · [Follow-up](../benchmarks/results-v03/boundaries.json) · [Lecture replay](../benchmarks/results-v03/longform.json)

## Release assessment

Suitable for a public **beta** as a local review tool and portable library. The strongest reason to use it is that an existing transcript, even from a different recognizer, can become a reproducible listening queue with editable context and an explicit budget. Validation is limited to English, two recognizers, mostly five-minute openings and imperfect references. Domain-specific acoustic gains, reliable omission detection, actual human savings, accessibility with assistive technology and transfer to larger recognizers remain open. The next decisive evidence is a [consented, counterbalanced pilot](../study/README.md) followed by a preregistered human study on fresh full recordings. No participant data has been collected.
