# Reproduce the v0.2 CPU study

[Results and limitations](RESULTS-02.md) · [Complete tables](TABLES.md) · [Method](ADAPTIVE.md) · [Numerical records](../benchmarks/results-v02)

## Rebuild the tables without audio

From a checkout, use Python 3.12 and [uv](https://docs.astral.sh/uv/). These instructions use Bash. PowerShell users can run the Python modules with the equivalent environment variables. Network access is required for missing packages and explicit data or model installation only.

```sh
uv sync --locked --all-extras
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmarks.study
```

This reads committed numerical JSON Lines and writes [TABLES.md](TABLES.md), [metrics.json](../benchmarks/results-v02/metrics.json), [cost.svg](cost.svg) and [confidence.svg](confidence.svg). It requires neither model files nor credentials. The numerical records include per-clip edit counts, word labels, risk scores, predictions, routing choices, CPU, wall time and worker memory observations. No original audio or reference text is required for this step. The separate lecture JSON files contain aggregate results.

## Partitions and estimands

* The [panel builder](../benchmarks/panel.py) uses SHA-256 ordering and round-robin speaker sampling. It excludes previously used clean ranks, the demo, duplicate IDs and duplicate normalized sentences across partitions. It rejects speaker overlap **between** fit, calibration and test. Fit has 240 recordings from 44 speakers. Calibration has 160 recordings from 29 different speakers. Both use equal counts from dev-clean and dev-other. Only these partitions were used for fitting and policy selection. Coefficients and primary comparison were frozen in commit `b8754f9` before scoring the new test panel. This is a project record, not independent preregistration.
* Test has 1,000 new utterances from 73 speakers. 400 are test-clean and 600 test-other. Test-clean speakers appeared in the older release on different utterances. The test-other speakers are new. Source recordings may share books and room acoustics. The pretraining corpora of third-party ASR models are outside our control. No closed claim of pretraining independence is possible.
* Within each source 60% receive no added noise, 20% receive 15 dB and 20% receive 5 dB RMS white noise. The seed derives from the utterance ID. A given utterance appears in **one** condition. These are independent condition groups, not within-utterance noise contrasts. The labels test-clean and test-other are original corpus categories.
* Test only evaluates within-distribution choices on read English. It treats each original utterance as one supplied window in a single 1,000-item allocation. No VAD, overlap, hidden continuation prompt, speaker clustering, hotwords, denoising or preceding text. Whisper Tiny multilingual is English-forced, greedy with word timestamps and no temperature fallback. Parakeet is TDT 0.6B v3 int8 ONNX. The Turbo subset uses beam five on the first three test utterances in each source × noise cell. See [model pins](../syllabraid/models.json).
* All routing ablations reuse exactly the same completed decodes. The measured cost is the **sum of selected decoder calls**. A full dual pass adds both calls. The assessment stage never sees the transcript reference when making choices. It uses audio features before decoding and Tiny signals for optional rescues. It does not charge once for acquiring both candidates and again for replay. Computation to collect counterfactual evidence is higher than any one of the single-pass policies.
* The **primary** policy is Direct 75 with zero reserve. Minimum takes the cheaper model under the fitted prices. Direct 25/50/75 choose a fraction of the incremental cost to all Parakeet. Full effort with no reserve equals Parakeet. Duration 50 substitutes duration for predicted gain, under the same quote. Reserve half/all spend half/all of Direct 50's incremental funds on optional second passes, paying full expert price. Always pair and Legacy trigger reproduce the 0.1 span and retry rules with the new fixed Tiny greedy / Parakeet pool. They are controlled ablations, not a rerun of 0.1's default Whisper Base beam-five configuration.
* Transfer checks remain separate. AMI SDM uses the first two eligible turns per meeting and speaker in test shard zero, duration 2–18 s. It yielded 22 turns over three meeting IDs, four speakers. The microphone may include other voices. There is no meeting diarization score from those excerpts. Earnings-22 uses eight more chunks per call from three calls in the first test shard, after skipping the first four eligible chunks. It is an accented financial speech resource without a per-accent analysis here. French and Spanish FLEURS use distinct sentence IDs 11–40 per language in TSV order, one recording each. No claim that speakers are new in those three transfer corpora. The English router is disabled for FLEURS.
* The long-form test uses the [MIT OCW lecture](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/resources/lecture-1-the-geometry-of-linear-equations/) from the first to the last provided caption time. Captions sometimes differ from the recording. The final caption ends in a partial sentence. Treat this as agreement against a proxy reference. The primary run includes conversion, VAD, routing, inference and checkpointing up to the final in-memory transcript. Control decoding reuses chosen outputs and obtains the missing model on the same windows. Its recomposed Adaptive text and times must equal the original. No controlled timing comparison is inferred from this reuse. Word labels for queue evaluation omit deletions. Counts of title terms are literal counts, not aligned precision or recall.

## Scoring

WER and CER use corpus sums of Levenshtein edits divided by total normalized reference word and character counts. Normalize with NFKC, case folding, apostrophe removal and punctuation, symbol and whitespace normalization. CER includes spaces. Numbers, contractions, fillers and abbreviations are not expanded. Word labels follow edit alignment. Deletions have no corresponding emitted word but contribute to WER and window labels.

With reference labels $y$ and predicted error probabilities $p$, Brier is mean squared error. ECE is $\sum_b |\sum_{i\in b}(p_i-y_i)|/n$ over ten equal-width probability bins. The raw comparator uses one minus confidence per word and one minus the product of word confidences per window, an imperfect independence approximation. Precision and recall use $p\ge0.2$. The top tenth uses a stable descending sort. The listening simulation gives a separate 10% audio-time budget to whole recordings. It uses the same greedy allocator for raw summed uncertainty, fitted word risks, window probability and reference edit counts. The oracle row uses unavailable information for comparison. It is not an exact knapsack upper bound.

95% percentile intervals use 10,000 paired speaker bootstrap draws, stratified by corpus source, seed 20261213. Resample all recordings for each speaker together. Recompute ratios of sums and keep both policies paired. These intervals describe realized assignments with a fixed model and fixed routes. They omit variation from refitting, rescheduling, machine load and repeated recordings. Secondary comparisons are exploratory, without multiplicity correction. Avoid pooling unlike datasets.

The host was a Linux x86-64 cloud VM reporting an Intel Xeon Platinum 8573C, four CPU cores of quota and 16 GiB RAM. Python 3.12.14, pinned dependencies, one inference thread per worker. Up to four principal capture workers and additional studies ran concurrently. Each model received a warm-up call on a second of zeros. `cpu` measures process CPU seconds and `elapsed` wall seconds around a decode. RTF is total elapsed divided by audio duration. Latency percentiles use per-record summed wall time. CPU utilization is process CPU seconds divided by elapsed time relative to one core. Raw per-model RSS snapshots and running worker peaks sampled every 50 ms include any other resident decoder. **These are shared-host measurements**, not isolated hardware speed guarantees. Quotes can diverge substantially from measured cost. No NVIDIA device or paid requests were used. GPU utilization, GPU memory and provider behavior are unmeasured. API cost for all offline runs is zero.

## Run inference from scratch

Review [licenses](../THIRD_PARTY.md). Keep the raw data, cache and transcripts private. Use a fresh work directory after any data, code or model change. The downloader verifies the [archive digests](../benchmarks/data.sha256). Use `--offline` for existing archives or `--check-only` for verification only. Alternatively obtain the pinned URLs in [acquire.py](../benchmarks/acquire.py) through your usual dataset tools.

```sh
# From the activated, locked checkout above
mkdir -p data runs
python -m benchmarks.acquire libri data
python -m benchmarks.panel data/LibriSpeech >runs/panel.jsonl
syllabraid install tiny parakeet turbo
export HF_HUB_OFFLINE=1
for part in fit cal test; do
  python -m benchmarks.capture runs/panel.jsonl runs/evidence --part "$part"
done
python -m benchmarks.learn runs >runs/refit.json
python -m benchmarks.assess runs cal >runs/cal.jsonl
python -m benchmarks.assess runs test >runs/test.jsonl
python -m benchmarks.transfer turbo runs/panel.jsonl >runs/turbo.jsonl
python -m benchmarks.capture runs/turbo.jsonl runs/turbo --models turbo
python -m benchmarks.transfer score runs/panel.jsonl runs/turbo >runs/turbo-scores.jsonl
```

The commands above run serially. To match the release topology use `--workers 4 --shard I` with I from 0 through 3 in separate processes for each main partition. Every worker needs RAM for both models. Wait for all shards. Interrupted capture skips complete records. Numerical scores can vary across CPUs, package builds and inference backends. Refitting will change time-based coefficients. Assessment deliberately reads the **shipped** profile with SHA-256 `d2a55d42755156fb7fca9b6d4eca805da62ff4ed5978ac9884285f825a178bd3`. To evaluate a local fit, freeze and replace the profile only in a separate checkout before scoring an unused evaluation set.

```sh
python -m benchmarks.acquire ami data
mkdir -p runs/ami
python -m benchmarks.transfer ami data/ami.parquet runs/ami >runs/ami/panel.jsonl
python -m benchmarks.capture runs/ami/panel.jsonl runs/ami/evidence
python -m benchmarks.assess runs/ami test >runs/ami.jsonl

python -m benchmarks.acquire transfer data
python -m benchmarks.languages prepare data runs
for group in calls languages; do
  python -m benchmarks.capture runs/$group/panel.jsonl runs/$group/evidence
done
python -m benchmarks.assess runs/calls test >runs/calls.jsonl
python -m benchmarks.languages score runs/languages >runs/languages.jsonl

# Optional noncommercial lecture evaluation under MIT OCW terms
python -m benchmarks.acquire mit-ocw data
python -m benchmarks.lecture data runs/lecture >runs/lecture.json
python -m benchmarks.lecture_pair data runs/lecture >runs/controls.json
```

To compare new measurements without changing the release record, use the following in the repository root.

```sh
python -m benchmarks.study runs
```

This writes to `runs/report`. Do not push any files from your run directory. The smaller [0.1 protocol](BENCHMARKS.md) covers forced-alignment timestamp errors, silence insertions and constructed speaker trials. Those measurements are historical and cannot be attributed to Adaptive.

## Interruption and sparse-hour test

```sh
python -m benchmarks.endurance
```

This uses a disposable job root and the bundled 5.855-second sample every five minutes for one hour. It cancels on the fourth first-pass message and checks that the first three saved decodes have identical file modification times after resume. It tests WAV conversion, mapped PCM, VAD, recovery and chronological assembly. A word midpoint inside known added silence is counted as a possible false detection. This proxy also responds to timestamp drift. The long gaps make this an intentionally light recognition workload. It cannot estimate throughput on an hour of continuous speech.

The lecture trial was started during development. It initially used the raw, timing and glossary warnings alongside fitted scores. The released queue adds a warning when fitted word error risk reaches 20%. The controls script reconstructs the intermediate warning-bonus policy and the final score-only policy on the same words, preserving the initial run's queue counts separately. Only the unmodified decoder outputs are required. The reported control run also precomputed 51 missing Tiny calls in reverse order when another worker became free, without changing inputs or results. Reproduction can run serially. The optional single-model review change was made after seeing these queue comparisons. The decoder-choice and recognition policies did not change. Later builds also log per-decode process CPU time. The original trial measured process CPU for the whole run and wall time for individual decodes.
