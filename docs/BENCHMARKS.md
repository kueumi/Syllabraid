# Evaluation protocol

[Complete result tables](RESULTS.md) · [Per-clip records](../benchmarks/results) · [Algorithm](METHOD.md)

These are small, deterministic research panels, not leaderboard submissions. All model downloads were free and the local runs used zero API dollars. No live cloud accuracy, cost or latency measurements were made.

## Reading the results

* Standalone Whisper Large v3 Turbo made 16 errors on the 959-word clean panel. It had the lowest WER in that comparison and a higher CER than the pair. The pair made nine more word errors, with a WER reduction interval spanning zero relative to Turbo. This trial provides no basis for recommending the pair over Turbo for pure accuracy.
* The primary contrast was the local Base English + Parakeet pair against standalone Base English. The clean WER reduction was 1.98 percentage points (95% paired speaker bootstrap interval 0.40 to 3.94). With added noise it was 3.34 points (1.47 to 5.50). Replacing Base English with standalone Parakeet explains most of the gain. **The pair did not demonstrate a WER advantage over Parakeet.** On clean audio it made one more error. In noise it saved one and the interval touched zero. The clean and noisy conditions reuse the same utterances.
* The English **development** ablation used 1,736 normalized reference words in 80 recordings. Beam five and greedy each made 112 errors, Parakeet 55, the initial uncalibrated mixed pair 68 and the fitted mixed pair 59. The dual-beam rule moved from 110 to 108. The development set was used to design and fit the rule and is optimistic. The held-out paths load a frozen table. No formal preregistration or multiplicity correction was used.
* A separate replay on the same test utterances with identical VAD windows made 46 errors for Whisper alone, 31 for selective cross-checking, and 25 with both decoders throughout. The selector requested 13/41 extra passes, avoiding 28. This estimates the number of invocations saved, not equivalent wall-clock savings. Parakeet alone still made only 24 errors. The initial recommended tradeoff for compatible speech is Parakeet Fast, adding the pair when you need disagreement evidence.
* Mean absolute word endpoint error relative to the Montreal Forced Aligner was 77.9 ms for the pair and 80.1 ms for Parakeet. Coverage differs. MFA itself is an estimate, not a manual gold standard. No statistically reliable timing improvement is established.
* The French sample yielded 42, 11 and 11 errors for multilingual Whisper Base, Parakeet and the pair respectively (237 words). The Spanish counts were 33, 3 and 5 (235 words). Unknown speaker clustering makes the utterance bootstrap exploratory. Do not extrapolate to other languages. English reliability bins may transfer poorly.
* On three Earnings-22 calls the counts were 68, 63 and 64 errors (361 words). This is a small financial-vocabulary sample from an accented-speech corpus. It includes abbreviations, filled pauses and inaudible annotations. No accent identity was inferred and there is no accent-stratified or terminology-specific score. Bootstrapping only three calls is unstable.
* The dialogue check uses four synthetic recordings, eight test speakers, 16 turns and inserted gaps. Actual overlap, reverberation, interruptions and natural speaker-count detection were not evaluated. A false-speech event means a word midpoint in a known silent interval. It can be a timestamp error. It does not measure all semantic hallucinations.
* No suitable university lecture dataset with verified redistribution and evaluation terms was established for this run. Natural multi-speaker meetings, real environmental noise, full corpora, manual word boundaries, GPU measurements, paid verification, long-session endurance and Large v3 (non-Turbo) are untested.

## Conditions

Linux x86-64 cloud CPU, four cores of quota, 16 GiB memory, Python 3.12.14, three inference threads unless noted, int8, no NVIDIA device. The launcher and GUI target additional platforms. Neither their speed nor Blackwell compatibility was benchmarked. Model revisions are fixed in [models.json](../syllabraid/models.json). See [uv.lock](../uv.lock) for package versions.

The standalone baselines receive the complete decoded recording. Whisper uses CTranslate2, beam five, temperature zero, no carried transcript and word timestamps. Parakeet uses the quantized TDT ONNX adapter. The pair runs Maximum Offline with Whisper first and Parakeet second, no vocabulary, no noise reduction, no speaker labels, default 0.78 threshold, verbatim. The standalone mode is identified by the top-level `mode` in the records. The nested settings use a Fast placeholder for standalone runs to bypass second-model validation. The standalone code explicitly sets beam five.

Duration is inference-path wall time including first model load, VAD and disk checkpoints when used, excluding common conversion, noise synthesis, scoring, user interaction and export. RTF = wall seconds / audio seconds. RSS is a sampled process peak (50 ms interval without GPU). NVIDIA sampling uses nvidia-smi when available. A missing measurement is null. Conditions share hardware but some trials overlapped development activity, especially Turbo, so timing is indicative, not a controlled throughput comparison. Run serially on an idle computer for cost comparisons. Errors saved per extra minute = 60 × difference in error counts / difference in wall seconds, only for a slower candidate.

Normalize with Unicode NFKC, case folding, apostrophe removal, punctuation and symbol replacement by spaces, and whitespace collapse. No number expansion or normalization of initials, fillers or tags. CER includes spaces. WER uses whitespace tokenization, which needs replacement for many languages without space-delimited words. Both are micro-averaged Levenshtein distances. Insertions in silent clips count toward errors. Bootstrap differences use 10,000 whole paired cluster draws with replacement, seed 431, and percentile limits. Cluster by LibriSpeech speaker, earnings call, or FLEURS utterance. Positive WER reduction favors the pair. Use the intervals as descriptive estimates.

## Reproduce

From the repository root with Python 3.12 and uv, use a disposable environment. These commands are for Bash. On Windows use a Bash shell with the corresponding Windows environment activation path or run the Python modules in PowerShell. Allow several GB for weights and archives. Keep benchmark data outside version control.

```sh
uv sync --locked --all-extras
source .venv/bin/activate
syllabraid install base.en base parakeet turbo speakers
mkdir -p data runs
for split in dev-clean test-clean; do
  curl -fL "https://openslr.elda.org/resources/12/$split.tar.gz" -o "data/$split.tar.gz"
done
(cd data && echo '42e2234ba48799c1f50f24a7926300a1  dev-clean.tar.gz
32fa31d27d2e1cad72775fee3f4849a9  test-clean.tar.gz' | md5sum -c -)
tar xzf data/dev-clean.tar.gz -C data
tar xzf data/test-clean.tar.gz -C data
python -m benchmarks.libri data/LibriSpeech dev-clean --per 2 > data/dev.jsonl
python -m benchmarks.libri data/LibriSpeech test-clean --per 1 > data/test.jsonl
python -m benchmarks.develop < data/dev.jsonl > data/candidates.jsonl
python -m benchmarks.calibrate < data/candidates.jsonl > data/calibration.json
diff syllabraid/calibration.json data/calibration.json
bash benchmarks/trial.sh data/test.jsonl runs
python -m benchmarks.run data/test.jsonl turbo > runs/clean-turbo.jsonl
python -m benchmarks.dialogue data/LibriSpeech data > data/duet.jsonl
python -m benchmarks.run data/duet.jsonl parakeet --mode fast --speakers 2 > runs/dialogue.jsonl
```

Use the original [OpenSLR 12 mirrors and checksums](https://www.openslr.org/12) if needed. The manifest takes the lowest SHA-256 ranks of utterance IDs within each speaker. Synthetic noise is independent zero-mean Gaussian noise at a nominal 10 dB relative to full-clip RMS, seeded with the first 32 bits of SHA-256 of the ID, with rounding and saturation. Natural noise is a separate condition. Dialogue alternates two clips per speaker in pairs with two seconds of inserted silence. Full clip intervals serve as approximate speaker regions including any internal silence. DER integrates miss, false alarm and confusion duration after optimal Hungarian speaker mapping, no collar, including overlap.

### Additional public panels

```sh
uv pip install pyarrow==26.0.1
hf=https://huggingface.co/datasets
rev=70bb2e84b976b7e960aa89f1c648e09c59f894dd
for lang in fr_fr es_419; do
  curl -fL "$hf/google/fleurs/resolve/$rev/data/$lang/test.tsv" -o data/$lang.tsv
  curl -fL "$hf/google/fleurs/resolve/$rev/data/$lang/audio/test.tar.gz" -o data/$lang.tar.gz
done
python -m benchmarks.fleurs data 10 > data/fleurs.jsonl
curl -fL "$hf/distil-whisper/earnings22/resolve/0a034f9ed86d33a3859d9025d3e621cf243773ab/chunked/test-00000-of-00038-6f4f182bdbb6f186.parquet" -o data/earn.parquet
python -m benchmarks.earnings data/earn.parquet > data/earn.jsonl
for panel in earn fleurs; do
  baseline=base.en
  if [ "$panel" = fleurs ]; then baseline=base; fi
  python -m benchmarks.run data/$panel.jsonl "$baseline" > runs/$panel-whisper.jsonl
  python -m benchmarks.run data/$panel.jsonl parakeet > runs/$panel-parakeet.jsonl
  python -m benchmarks.run data/$panel.jsonl "$baseline" --mode offline --second parakeet > runs/$panel-pair.jsonl
  python -m benchmarks.report runs/$panel-{whisper,parakeet,pair}.jsonl
done
curl -fL "$hf/gilkeyio/librispeech-alignments/resolve/0daa1eb43dda38ee6ce752e785555380e5628f5c/data/test_clean-00000-of-00001.parquet" -o data/wordtime.parquet
OPENBLAS_NUM_THREADS=1 python -m benchmarks.ablate data/test.jsonl data/wordtime.parquet > runs/ablation.jsonl
python -m benchmarks.report runs/clean-{whisper,parakeet,turbo,pair}.jsonl
python -m benchmarks.summary
```

The last command reads the checked-in release measurements. The FLEURS panel takes the first ten distinct sentence IDs in each test TSV, first recording per ID. Earnings-22 uses the first four chunks of at least five seconds per call in shard zero. Timing replay decodes both models once on each shared window, using one inference thread, then evaluates four selectors on that evidence. The selective count is counterfactual. Matched word MAE averages the absolute deviations of start and end for equal normalized words in the edit alignment. The reference is automatically aligned. Never tune on these evaluation transcripts.

### Your own recordings

Use one JSON object per line with fields like the following. All times are in seconds. Relative paths resolve from the working directory.

```json
{"id":"talk-01","audio":"data/talk.wav","text":"Good morning","language":"en","speaker":"session-1","split":"heldout","words":[{"text":"Good","start":0.1,"end":0.5},{"text":"morning","start":0.5,"end":1}],"turns":[{"speaker":"A","start":0.1,"end":1}],"silences":[[1.2,2.5]]}
```

Only id, audio, text and split are required. Optional reference fields enable timestamp, DER and false-speech metrics. Use disjoint speakers or sessions for development and test. Include license, reference provenance, and region or domain annotations supplied by the dataset. Use identical short clips for baselines that cannot handle long audio. Add `--speakers -1` to an application mode to evaluate automatic speaker count. The harness deliberately has no paid mode.
