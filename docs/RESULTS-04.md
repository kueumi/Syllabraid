# Full recordings · where the budget goes

**Four complete recordings, eight transcripts, no human outcomes.** At a 5% playback budget the default transcript-only planner covered **13.22%** of reference edits versus **10.27%** for lowest confidence first. The paired difference was +2.95 percentage points. It lost on one lecture. The larger exact table covered more edits. The fitted model did not establish a benefit over raw uncertainty when both used exact scheduling.

[Prospective protocol](PROTOCOL-04.md) · [All tables](TABLES-04.md) · [Numerical records](../benchmarks/results-v04/records.jsonl) · [Algorithm audit](AUDIT-04.md) · [0.3 results](PROOF-RESULTS.md)

## Design and unit of analysis

The protocol and choice of transcript-only defaults were committed in `0212f64` before recognition. Both CPU int8 models used the same 1,213 Silero windows. Capture began with the implementation in `16c8728`. The scorer, technical list, costs, paired reductions and tables were committed in `9d261d7` before inspecting outcomes. Replay ran in a separate clean export of that commit. All eight schedules were generated without any reference input, before the reference pass. This is a local time-ordered freeze, without independent registration. No model, threshold, context or optimizer setting was selected using these results.

The two MIT classes and two Earnings-22 calls total **16,924.28 s (4 h 42 min 4 s)** and 35,474 unique normalized reference words. Both models processed every recording. Count each reference once per hypothesis for pooled metrics. Whisper Tiny started at 19.89% WER and Parakeet at 19.09%. Across both, the alignment counted 6,136 substitutions, 2,854 insertions and 4,838 deletions. No errors were corrected during this experiment.

For each transcript divide the number of reference edits whose full evidence interval lies in the queue by its total edits. Average the two fractions per recording, then average the four recordings. This prevents long recordings from dominating the primary statistic. The two transcripts share the audio and reference. The four sources are also a convenience sample from just two domains. No population interval or significance claim is justified. Neither generalization to new instructors and languages nor absence from ASR pretraining has been established.

| Full recording | Minutes | Auto | Lowest confidence | Difference |
|---|---:|---:|---:|---:|
| Earnings-22 4470010 | 29.05 | 16.49% | 8.24% | +8.25 pp |
| Earnings-22 4469669 | 123.45 | 12.05% | 7.65% | +4.40 pp |
| Multivariable calculus | 50.83 | 13.90% | 12.71% | +1.19 pp |
| Number theory | 78.74 | 10.46% | 12.49% | −2.03 pp |

Leaving out each recording in turn gave **+1.19 to +4.61 points**. The advantage comes mostly from calls. Across just these two lectures, the mean change was **−0.42 points**. Neither lecture warrants a general claim of better academic proofreading. Auto at 5% reached 13.96% versus 11.76% on Tiny and 12.48% versus 8.78% on Parakeet. Pooled auto coverage was 1,739 of 13,828 edits (12.58%). Its selected-position precision was 63.67% versus 74.43% for lowest confidence first. More coverage came with more false alarms. On the strict internal substitution sensitivity the pooled scores were 14.35% and 15.31% respectively.

### Playback budget and solver choice

| Playback | Chronological | Lowest confidence | Transcript auto | WAV auto | Auto exact runs out of 8 |
|---:|---:|---:|---:|---:|---:|
| 1% | 1.01% | 2.15% | 6.24% | 5.87% | 6 |
| 2% | 2.17% | 4.67% | 8.11% | 7.63% | 4 |
| 5% | 5.35% | 10.27% | 13.22% | 12.93% | 2 |
| 10% | 10.49% | 18.87% | 24.09% | 23.69% | 2 |
| 20% | 21.72% | 36.42% | 43.56% | 42.72% | 0 |

* **Optimization mattered more than the score choice here.** At 5%, fitted exact reached 19.35% versus fitted greedy at 11.64%. Auto used exact only on the shortest recording. The raw-exact control optimized unmodified one-minus-confidence and reached 19.72%. Fitted exact covered 2,601 pooled edits versus 2,561 with raw exact. Equal-weight and pooled rankings can disagree. The fitted objective cannot guarantee a better reference outcome. The CLI's unfitted heuristic includes additional warnings and a floor. Use the benchmark implementation to reproduce the pure raw control.
* **Calibration transferred unevenly.** Tiny's number-theory emitted error calibration worsened from 3.33 to 5.29 ECE points and Brier from 0.0668 to 0.0777. For the long call the same metrics improved from 4.68 to 3.12 and 0.1087 to 0.0895. The native scores of the two recognizers have different meanings. Read the per-transcript bins before interpreting individual percentages.
* **Context changes the definition of coverage.** At 0.2 s padding per side, auto reached 17.93% with 1,881 starts, but only 2.48% pooled coverage when required to contain the original 0.4 s evidence. At 1.0 s it reached 8.25% with 582 starts and 10.90% pooled at the common criterion. Shorter evidence is easier to cover. Adequacy for people remains unmeasured.
* **Terminology is a separate objective.** Auto covered 62 of 359 technical edits (17.27%) versus 15.04% for lowest confidence. Fitted exact covered 22.56%. Doubling generic priority terms raised priority coverage from 15.40% to 23.87% but lowered technical coverage to 9.75%. The list for evaluation was kept separate from ranking. This result does not test an instructor-supplied dictionary.
* **Starts cost time.** Playback-only exact scheduled 805 starts across 1,692 seconds. With two hypothetical seconds per clip included in that same total allowance, exact planning chose 244 starts and 1,204 s of audio for 13.05% recall. Stopping the original playback-only order when the next clip would exceed the cap gave 390 starts, 898.1 s and 12.40%. These strategies do not include typing, navigation, replay or missed corrections. Charging each start retrospectively at two seconds, the ordinary auto queue yields 25.52 reference edits per modeled minute and chronological playback 26.07. See [sensitivity tables](TABLES-04.md#clock-sensitivity-at-5).

## Reference and timestamp concerns

All call token rows were retained, including 3,461 without timestamps on the short call and 1,181 on the long one. Timed coverage is particularly weak for the short call. Caption start and end metadata can extend beyond the decoded audio by a fraction of a second. No file was clipped to improve a score. Caption conventions, normalized numbers, acronyms, disfluencies and substitution ties all affect the alignment. Full references avoid the excerpt endpoint selection issue but do not establish verbatim ground truth.

Auto reached 15.98% of emitted edits and just 6.24% of deletions. **Post hoc diagnostic**, separate from the frozen primary outcome. The 302 covered deletions sit on just 70 positions. A single selected position on the long Parakeet call receives credit for 78 missing words. The corresponding audio may lie far outside the clip. Counting positions with at least one edit only once gives 13.89% mean recall versus 11.53% for lowest confidence. Also 518 of 3,970 fitted-exact covered positions had a reported duration below 50 ms, versus 1,368 of 68,965 overall. This concentration may favor short or collapsed timestamps. [Counts](../benchmarks/results-v04/concentration.json) use the saved queues unchanged. No new tuning or exclusion was performed.

## Runtime on shared Linux CPU

The host allowed four CPU cores and 16 GiB RAM. Four single-thread workers processed independent windows. Measured aggregate decoder CPU time was 1,025 s for Tiny and 3,637 s for Parakeet. Parallel capture loops took about 261 s and 952 s respectively. These are research throughput measurements on the same machine, excluding initial conversion and VAD. Per-window wall sums overlap across workers. Worker peak RSS high-water marks were about 345 and 1,646 MiB. They can include inherited process memory and model loading. They are neither total machine peaks nor isolated model allocations. No GPU was used.

Across eight transcripts, median feature CPU was 0.193 s without WAV and 0.999 s with WAV. Median 5% scheduling CPU was 0.039 s auto, 0.024 s greedy, 1.581 s exact and 1.649 s exact with fixed starts. At 123.45 minutes exact took 6.17–7.07 CPU seconds, compared with 0.043–0.045 s for auto. Replay process high-water marks reached 99.3 MiB including both reports and the larger tables. Times are single-run measurements under shared load. The largest exact comparison used an explicit 150-million-cell safety ceiling. The shipped default remains eight million. Replanning interactively at the larger ceiling could take seconds per edit.

## Reproduce

For the tables alone, run `python -m benchmarks.full.report` in a checkout with Python 3.11+ and no model downloads. The primary tables read numerical records only. The separate concentration check needs the private plans and references. To recompute its equal-position mean, average each policy's `anchors_with_an_edit` divided by that record's total over the eight rows.

For a full rerun, first review [rights](../THIRD_PARTY.md) and [input hashes](../benchmarks/full/sources.json). Use an empty private work folder, a Python 3.12 environment and adequate space for downloads, models, PCM and intermediate transcripts. The measured run used the Linux CPU backend and all extras. The 0.4 release retains the same model revisions, scoring and settings. For the frozen code export commit `9d261d7`. The post hoc diagnostic was added later.

```sh
uv sync --python 3.12 --locked --all-extras
uv run --no-sync syllabraid install tiny parakeet
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 HF_HUB_OFFLINE=1
uv run --no-sync python -m benchmarks.full.capture runs/repeat04 --workers 4
uv run --no-sync python -m benchmarks.full.study runs/repeat04 --out runs/repeat04/numbers
uv run --no-sync python -m benchmarks.full.report --records runs/repeat04/numbers/records.jsonl --out runs/repeat04/tables.md
uv run --no-sync python -m benchmarks.full.diagnose runs/repeat04 --out runs/repeat04/numbers/concentration.json
```

The capture command uses ordinary HTTPS for the fixed datasets even with the model hub offline. To avoid all downloads during capture, put every verified input in `runs/repeat04/downloads` under its manifest filename and use `--offline`. Use `--resume` only after all four inputs have been prepared, with the identical model files, environment and settings. Use a new directory after changing any of them. Lower the worker count on a smaller host. The `study` step with `--reuse` reuses the private plans. Only the supplied numerical reports are expected to match byte-for-byte. Parallel timing and recognizer outputs may vary. Do not publish the working directory.
