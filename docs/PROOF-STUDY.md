# Reproducing the 0.3 playback study

[Prospective design](PROTOCOL-03.md) · [Method and proof](PROOF-MATH.md) · [Findings](PROOF-RESULTS.md) · [Frozen tables](PROOF-TABLES.md) · [Corrected reference analysis](PROOF-REPAIRED.md) · [Switching overhead](PROOF-EFFORT.md)

## Rebuild without any speech data

The repository includes [per-transcript numeric records](../benchmarks/results-v03) with no panel audio, words or reference strings. These commands use Bash, Python 3.12 and [uv](https://docs.astral.sh/uv/). Windows users can activate .venv through Scripts and set the thread variables in PowerShell.

```sh
uv sync --locked --all-extras
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmarks.proof.report
python -m benchmarks.proof.repair
python -m benchmarks.proof.effort
git diff --exit-code -- docs/PROOF-TABLES.md docs/PROOF-REPAIRED.md docs/PROOF-EFFORT.md docs/review.svg
```

Initial package installation may require the internet. Report regeneration works offline. Regeneration uses recorded timing values. Running inference or measuring CPU again will produce different times. The code supports an alternate `--out` directory. The main evidence is a gzip-compressed JSON Lines file with one row per source and model. Each includes a hashed audio identity, category, cluster, noise assignment, duration, reference count, timings and totals. The `budgets` field maps playback percentages to method names and selected counts. Each entry contains selected positions, ticks, positive positions, covered edits, substitutions, insertions, deletions, priority edits and strict substitutions. Calibration arrays store count, probability sum, positive count and squared-error sum in ten bins. Random entries are arithmetic means over ten seeded permutations. Restored calls and clip counts are separate. The [release note](PROOF-RESULTS.md) is a written interpretation.

## Design history

* Project protocol commit `0ff9cff` preceded independent inference. [Preparation and capture](../benchmarks/proof) were committed in `5679099`. Only file layouts, availability, checksums and durations informed the panel. The earlier MIT 18.06 lecture was development material.
* Fitting and library code were committed in `f7b3e06`. Scoring, baselines, ablations and statistical analysis were frozen at `00f84d2` before opening independent scores. Capture ran while the library was developed, without a scoring loop. There was no external preregistration. The profile SHA-256 is `4f97d104b4ff359c5fb6c95de0849936c36b5e9cfe63e615b8545d5381804301`.
* Commit `590238c` preserved the original results, recorded a reference extraction problem and specified the subsequent check before rescoring. **Important deviation** — 654 Earnings-22 tokens without individual times were omitted by the timed-word filter. One call lost 581 words. The follow-up keeps contiguous tokens up to the first timestamp at or after the cutoff, remeasures all four calls and verifies that selected times and anchor counts are unchanged for nonoracle schedules. The frozen tables are intentionally preserved. Use the repaired counts when interpreting WER. Additional effort and switching analyses are exploratory. No tuning on this panel.

## Recreate the measured recognizer outputs

Read [data terms](../THIRD_PARTY.md) first. The [pinned downloads](../benchmarks/proof/sources.json) occupy about 5.4 GiB before decoding. Allow at least 10 GiB free plus space for model files. Source licenses vary. If the data is unavailable to you, use the numerical replication above. Do not distribute downloads, private working folders or transcripts.

```sh
syllabraid install tiny parakeet
python -m benchmarks.proof.prepare runs/v3
export HF_HUB_OFFLINE=1
python -m benchmarks.proof.capture runs/v3
python -m benchmarks.proof.study runs/v3 --workers 3 --out runs/v3/numeric
python -m benchmarks.proof.report --records runs/v3/numeric/records.jsonl.gz --out runs/v3/reports
python -m benchmarks.proof.repair --remeasure runs/v3 --records runs/v3/numeric --out runs/v3/reports
python -m benchmarks.proof.effort --replay runs/v3 --records runs/v3/numeric --out runs/v3/reports
```

Use `prepare runs/v3 --offline` if the source files are already available under runs/v3/downloads. File hashes are mandatory. Run one capture worker on small hosts. The original run used four concurrent processes with `--workers 4 --shard I`, one for each I from 0 to 3, each with a single inference thread. Wait for all workers before scoring. Rerunning the identical capture skips completed outputs and can resume window checkpoints. Use a fresh directory if the model revision, implementation or inputs change. The measured machine was a shared Linux x86-64 host, Intel Xeon Platinum 8573C, four CPU cores of quota, 16 GiB RAM, Python 3.12.14. No GPU or paid verification. Shared load, warm model caches and filesystem activity affect timings. Each reported time uses process CPU seconds unless explicitly labeled otherwise. ASR wall times are retained, without interpreting them as isolated latency.

## Refit without leakage

Use the LibriSpeech preparation, panel and three capture commands from [the earlier study](STUDY.md#run-inference-from-scratch), through creation of all 1,400 local evidence files. Keep those recordings and their paths available. Then run

```sh
python -m benchmarks.proof.learn runs --out runs/proof-refit.json
```

The shipped profile is used for the release evaluation. The old 0.2 test set was already examined and is now the fit set for this model. Recalibration uses the combined 0.2 fit and calibration speakers. The 0.3 panel is English long-form speech from separate recordings and domains, never supplied to fitting. A refit can differ numerically across hardware. Evaluate future changes on new material. The pretraining data of third-party recognizers and the independence of all voices between public sources are outside our control.

## Recording and label construction

The 50 unique sources yield 14,763.1835 seconds. Use the first five minutes of 47, and all of three shorter sources. They consist of 18 TED-LIUM talks including science presentations, 16 Rev16 podcast episodes including interviews, 12 MIT OCW math and computing lectures, and four Earnings-22 calls. Episodes and instructors can recur. We did not classify speakers by accent or verify per-accent representativeness. Ten sources receive seeded white noise at 10 dB SNR. Noise and domain are not randomized separately. English language, CPU int8, greedy Whisper Tiny and the pinned Parakeet TDT v3 process the same mono 16 kHz audio through Fast mode and its existing VAD and overlap handling. The two transcripts represent the same recording. They are never independent bootstrap units.

Course caption cues use midpoint cutoff, calls use word times with the repair described above, and complete recordings use full references. For the 31 remaining sources with untimed full references, choose a single prefix length minimizing the sum of normalized token edit distances to the two hypotheses. Tie-break by proximity to average hypothesis length then smaller index. A lower bound on edit distance is the difference in lengths, which bounds the search exactly. This use of both hypotheses is for **label construction only**. It may bias boundary alignment. Report a separate timed-or-complete subset. Remove specified nonspeech tags, normalize Unicode and punctuation as in 0.2, and do not expand numbers or repair grammar. Use RapidFuzz Levenshtein opcodes. The [labeler](../benchmarks/proof/labels.py) assigns distinct events to emitted positions and credits each covered edit once. A deletion's evidence can lie outside that position's padded interval. The strict sensitivity counts only internal alphabetic substitutions with words longer than one character and excludes specified filler and noise tokens. It cannot fix every transcription or reference error.

## Controls and uncertainty

1. Chronological plays the prefix, including initial silence. Random takes ten seeded word orders and averages the counts. Lowest-confidence-first orders individual words by uncertainty. Disagreement prioritizes absent or unmatched local words in the other decoder, then breaks ties using raw uncertainty.
2. Raw cues sum native uncertainty. The 0.2 common-context control sums 0.2 word estimates over its original cue groups, pads to the outside word evidence bounds, sorts by score density, charges only marginal union time and retains a best-single-cue safeguard. The exact original 0.2 function is reported separately with its own clip lengths and cue membership. Its original timing rules allow credit without the required context.
3. Fitted greedy uses the proposed values and sorts by benefit per standalone tick, admitting a word if the incremental union fits. Raw exact uses one minus confidence. The emitted variant removes deletion benefits. The text variant omits waveform features. Priority and disputed variants double their associated benefits. The disputed variant uses both decoders, so its compute cost includes a second full pass. The primary schedule uses one transcript and the optional audio features. The oracle uses actual counts, providing an upper bound only for the common-context problem.
4. Each budget is independently scheduled. The 5% primary endpoint averages source-level recall after averaging both recognizers within each source. Divide covered edits by reference-alignment edits for each transcript before averaging. Bootstrap 37 whole groups with replacement 10,000 times, seed 31003. Recompute the weighted mean of the paired differences by recording in each draw. Percentile intervals reflect sampling variation conditional on the observed transcripts and fit. Subgroups with three or four clusters are particularly uncertain. Additional tests are exploratory and unadjusted for multiple comparisons.
5. Pooled anchor precision is the number of selected positions with any edit divided by selected positions. Multiple edits at one anchor raise recall counts but only one precision hit. Residual WER assumes perfect removal of all covered edits without new ones. The priority metric counts reference edits associated with numbers, negation or a fixed list of units and domain terms, using hypothesis text for insertions. It is a lexical proxy. Full playback occupancy, calibration, per-model tables and CPU measurements are in the linked reports.

## Development checks

```sh
python -m benchmarks.proof.secondary
python -m benchmarks.proof.boundaries
# After recreating the earlier lecture capture described in STUDY.md
python -m benchmarks.proof.longform data/research runs/lecture
```

The last command expects mit.vtt in the supplied first directory and lecture.wav plus private.json in the second. Replace paths as needed. The demo checks require an installed local Parakeet and use a precomputed Tiny draft. The secondary pilot measures one warm full-recording call against four short ones. The follow-up compares padding and lexical bracketing. Neither is independent confirmation. No experimental spelling patch is written to app transcripts. The demonstration and [human pilot](../study/README.md) are separate from release validation.
