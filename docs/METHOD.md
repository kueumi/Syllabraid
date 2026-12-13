# How Syllabraid makes a decision

Syllabraid is an experiment in making recognition errors discoverable and inexpensive to review. The approach combines known techniques. No claim of algorithmic priority is implied. The distinctive design choice is to calibrate a pair specifically where it disagrees, decide on whole competing runs, keep an abstention path, and save the evidence with the recording.

## Signal and schedule

PyAV demuxes the first audio stream, resamples to mono 16 kHz signed PCM, and writes a seekable WAV cache. Timestamps are relative to decoded audio, including its silence. Gaps in container presentation timestamps, edit lists, and video start offsets aren't independently reconstructed. A memory map avoids expanding the entire waveform into RAM. Silero VAD runs in two-minute blocks with a 0.35 threshold, 120 ms minimum speech, 300 ms minimum gap, and 180 ms padding. Closely spaced spans are merged up to 22 seconds. Longer spans split at the quietest 20 ms frame between 16 and 21 seconds. Half a second on each side provides context. Adjacent windows own words by midpoint relative to the midpoint of the gap. Timing jitter can still cause boundary omissions or duplicates.

Optional denoising uses a 512-sample Hann window with 128-sample hop. Subtract the 12th percentile spectral magnitude per bin with a 0.3 gain floor. This can attenuate quiet consonants. It is disabled by default.

Fast uses greedy decoding. Other Whisper first passes use a beam of five. The alternatives are another decoder at beam five, or the same Whisper model with a greedy search. Temperature is zero. There is no chain of previous Whisper prompts. Parakeet runs a single TDT strategy, so a different model is required to cross-check it. Whisper terms enter as hotwords. They can bias the decoder, including erroneously. Parakeet has no such prompt here.

For a window of n words with raw decoder scores p, compute

```text
risk = sum_i max(0, threshold - p_i)
retry if risk >= 0.22 + 0.012 n
```

An empty first decode on a speech window or a repeated sequence (1–6 words, three consecutive copies) also triggers a retry. The form approximates comparing expected avoidable mistakes against a fixed launch cost plus a length-dependent cost. It is a tunable heuristic, not a trained cost model. Accurate and Hybrid gate the second local pass this way. Maximum Offline always requests it. A cross-check incompatible with a detected language is skipped. Explicit unsupported language/model combinations are rejected. Agreement alone cannot reveal shared omissions. The loop detector never deletes a repetition by itself.

## From tokens to competing spans

Whisper supplies grouped words and probabilities. Parakeet supplies token times and log probabilities. We join continuation tokens to the preceding word and take the minimum probability across the first and subsequent alphanumeric pieces. These scales are different. SentencePiece spacing and imperfect language boundaries can affect the grouping.

Normalize alignment keys with Unicode NFKC and case folding, retaining letters, digits and combining marks. Raw surface strings remain intact. Dynamic programming aligns the two word sequences with insertion and deletion cost 1. The diagonal cost is

```text
C(i,j) = min(1.25, 0.22 |mid_i - mid_j|)
         + 0                                        if keys agree
         + 0.8 + 0.2 normalized_Levenshtein(i,j)    otherwise
```

The last two lines are alternatives added to the first. Compute the minimum total cost, with a diagonal tie preference. Complexity is O(nm) time and space per short window. Adjacent columns with differing keys or gaps form a single dispute. Treating each run as two arcs in a confusion network keeps a hypothesis such as “a part” intact against “apart”. We never generate a third spelling from a language model. Agreement keeps primary typography and averages each time endpoint weighted by raw confidence. A final monotone projection clamps times to the window and prevents crossing, potentially creating a zero-length word.

## Reliability and conservative minimum risk

We collected full-clip beam-five and greedy Base English and int8 Parakeet v3 scores on 80 LibriSpeech **dev-clean** clips. Align normalized words against their references. A word in an exact matching block is a success. Counts include insertions as failures. Deletions have no decoder score. General bins split at 0.35, 0.65, 0.85, 0.95 and use (hits + 2)/(count + 4). For the Base English beam-five / Parakeet pair, fit on disputed tokens only. Merge the two highest bins, use (hits + 1)/(count + 2) and weighted isotonic regression. The lookup is frozen in [calibration.json](../syllabraid/calibration.json). Scores for other models are clipped raw scores. The general Parakeet lookup still comes from English. There is no supported claim that this yields calibrated probabilities in another domain.

Let R be the lookup, V the set of comma/semicolon/newline-separated term keys, and L the loop flag. For each arc compute a length-normalized score

```text
s(h) = mean over w in h [ log(R(w)/(1-R(w))) + 0.4 I[key(w) in V] - 2 I[L(w)] ]
s(empty) = 0
q(B) = sigmoid(s(B) - s(A))
```

The mean limits overconfidence from correlated subwords. The word bonus only helps candidates that actually contain the term. Whole phrases can prompt Whisper, but the local bonus applies only to a matching word key. A gap has neutral evidence. q is **relative support**, not a probability that one of these readings must be correct. Under a two-choice surrogate loss, switching incorrectly costs 0.66 and retaining A incorrectly costs 0.34. Choose B when 0.66(1−q) ≤ 0.34q, or q ≥ 0.66. This is minimum expected loss over the two arcs under the surrogate. It does not minimize true transcript WER. All disagreements stay flagged, including an adjacent word when a gap wins. If no word survives, consult the dispute list. All local candidates, timestamps, raw scores and decisions remain in JSON.

In development the uncalibrated pair made 68 word errors, the fitted pair 59, and Parakeet alone 55. Inspection showed highly confident errors in disagreements, including name variants and split words. Conditioning reduced the impact of confident errors from the weaker model. The fitted rule still did not beat the stronger model. See [evaluation](BENCHMARKS.md) for unseen trials. More candidates, alternative priors, reverberation, and larger domain-specific calibration sets are future experiments. No test references are read by the application.

## Verification and review

Hybrid sends at most one request per retried window with disagreement. It includes up to ten disputes and the continuous audio interval from the first to last included dispute padded by 650 ms, potentially including intervening speech. Candidate text and scores cover the whole window. The preceding context is capped at 35 words and 240 characters. The model must choose A, B or abstain for each ID. A validated vote at confidence ≥ 0.90 may change a decision. No generated free-form text enters the verbatim transcript. Unresolved alternatives remain available. The self-reported cloud confidence is uncalibrated.

Speaker labels are experimental. Pool recognized words over about 2.6 seconds or pauses longer than 550 ms. Embed these crops using the 3D-Speaker model through sherpa-onnx. Apply average-linkage clustering on unit vectors, using a supplied count or a 1.08 distance threshold. Fit on at most 2,000 regularly spaced embeddings and assign turns to normalized centroids. Labels are local to a file. This cannot separate overlapping voices or identify people. Word errors and inaccurate timestamps affect the crops and labels.

## Related work and model selection

* [Fiscus, ROVER, 1997](https://www.nist.gov/publications/post-processing-system-yield-reduced-word-error-rates-recognizer-output-voting-error) and [Mangu, Brill & Stolcke, 2000](https://doi.org/10.1006/csla.2000.0152) motivate alignment, confusion networks and expected error decisions.
* [OpenAI Whisper](https://github.com/openai/whisper) Large v3 covers broad multilingual transcription. Large v3 Turbo trades decoder depth for lower computation. [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) is the inference implementation used for both, with CPU quantization and CUDA support. [WhisperX](https://github.com/m-bain/whisperX) offers language-specific forced alignment and pyannote integration. Its extra alignment stacks and model access steps are unnecessary for this initial distribution.
* [NVIDIA Parakeet TDT v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) brings a different acoustic and decoding architecture across 25 European languages. [onnx-asr](https://github.com/istupakov/onnx-asr) supplies token-level evidence without a full NeMo install. The local tests motivated recommending it as a first choice for supported CPU tasks.
* [Canary 1B v2](https://huggingface.co/nvidia/canary-1b-v2) adds translation across European languages. [Qwen3-ASR](https://huggingface.co/Qwen/Qwen3-ASR-0.6B) covers more languages and dialects and offers separate forced alignment. These were reviewed from documentation only. Their incremental value and memory costs here remain open questions.
* Candidate engines implement the Decoder protocol in [models.py](../syllabraid/models.py). Register a pinned artifact, an installer/check, loader, language policy and UI labels. Add a known-audio test and evaluate against frozen baselines before adding calibration. Inference is single-job and serial by design. The in-process LRU holds up to two configurations, and completed windows are cached per job. Parallel GPU inference and batching need memory and latency evidence before becoming defaults.
