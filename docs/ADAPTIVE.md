# Choosing a decoder before paying for it

The first release used two recognizers and selected between disputed phrases. Its clean trial found 24 Parakeet errors and 25 errors after combining Parakeet with Whisper Base English. That motivated a different question. Given a finite budget, which windows deserve the stronger recognizer in the first place?

The 0.2 engine makes three independent decisions. It prices CPU work, estimates when a more expensive decode should avoid edits, and assigns listening time. Confidence is evidence for review. The system never changes spoken words just because a confidence score is low.

## Runtime architecture

```mermaid
flowchart LR
  A[Local media] --> B[PyAV to mapped PCM]
  B --> C[Silero VAD and low-energy boundaries]
  C --> D[Window features and cost estimates]
  D --> E[Recording-wide allocation]
  E --> T[Tiny greedy]
  E --> P[Parakeet TDT v3]
  T --> F[Word and window risk]
  P --> F
  F -. optional reserve .-> R[Recheck with Parakeet]
  R --> H[Align and retain both readings]
  H --> G[Overlap ownership and timing]
  F --> G
  G --> I[Speaker labels, cues, glossary and listening queue]
  I --> J[Python API, CLI or editor]
```

The [legacy path](METHOD.md) remains available. Both paths stream decoding to a local 16 kHz mono PCM file, detect speech in two-minute blocks, merge nearby speech into cores of at most 22 seconds, and add up to 0.5 seconds of context on each side. Word midpoints determine ownership at the midpoint between cores. Times are bounded and ordered after cropping. These operations cannot ensure forced-alignment quality. Long files use memory mapping. Inference runs sequentially with at most two cached decoder instances. The candidate and final JSON structures scale with the word count. Audio, settings and intermediate decodes for durable jobs stay in the user's private library.

## Costed routing

All fitted parameters live in [router.json](../syllabraid/router.json). The profile covers English, Tiny multilingual greedy and Parakeet TDT v3 with CPU int8. Cost fitting used one inference thread. Extrapolation to other CPUs, thread counts, microphones, vocabularies or preprocessing can be poor. Use a local profile before drawing operational conclusions from timings.

For window duration $d_i$, nonnegative least squares on development decodes estimates warm process CPU seconds $c_{im}=a_m+b_m d_i$. On this host Tiny has substantial fixed overhead, while Parakeet cost grows more rapidly with duration. For the trained profile, the two lines intersect near 3.2 seconds. The cheaper option below that point is already Parakeet.

Before ASR, compute 20 ms frame energy quantiles, level variation, changes between frames, zero crossings, two spectral energy ratios, quiet-frame fraction and clipping rate. Include log duration. Standardize on the fit set and bound feature excursions to four standard deviations. A ridge fit predicts the difference in normalized edit counts per second, using the same realized noise and transcript reference for both decoders.

$$
y_i=(E_{i,T}-E_{i,P})/d_i, \qquad
\hat g_i = d_i\max(0,\hat b+\hat w^\top z_i).
$$

Here $E$ denotes a **word edit count**, and $z_i$ the bounded acoustic features. Ridge uses a fixed penalty of $0.2n$ on the slopes, with the sample mean removed from the target. Fitting a continuous difference allows the stronger model to lose on individual windows. Negative predicted gains are clipped at allocation. Predicted benefit can be wrong and a direct choice supplies no evidence from the unrun model.

For effort $f$ and reserve fraction $r$ in $[0,1]$, define

$$
C_0=\sum_i \min(c_{i,T},c_{i,P}),\quad
\Delta_i=\max(0,c_{i,P}-c_{i,T}),\quad
B=C_0+f\sum_i\Delta_i.
$$

Choose binary upgrades to maximize $\sum_i x_i\hat g_i$ subject to $\sum_i x_i\Delta_i\le (1-r)(B-C_0)$. The relaxed Lagrangian buys upgrades where $\hat g_i>\lambda\Delta_i$. Sort positive affordable upgrades by this ratio, skip those that do not fit, and compare the selection with the single most beneficial affordable upgrade. This is a standard modified greedy knapsack heuristic. For nonnegative benefits it obtains at least half of the optimum **predicted** benefit because the fractional optimum is bounded by the feasible greedy prefix plus one item. It offers no guarantee about actual word errors. At effort 1 with zero reserve the implementation explicitly selects Parakeet for every window. At zero effort it chooses the cheaper model.

The balance after first passes can buy a second decode only when reserve is positive. A separate ridge model trained on Tiny output features estimates remaining recoverable edits $E_{i,T}-E_{i,P}$. Re-rank by benefit divided by **full** Parakeet cost. The Tiny cost is sunk. The combined quote must stay below $B$. This is an estimate of CPU work, never a hard time limit. Startup, contention, I/O, speaker labeling and segmentation are outside it. Short jobs can leave funds unused. Files in a CLI batch have separate budgets.

Direct routing was promising in development. Confidence-triggered retries spent much of the same budget on initial passes. An upgrade retains the entire expert window and records time-aware dynamic-programming alignments to Tiny for review. Splicing words based on incompatible confidence scales can make the expert worse. The general two-way minimum-risk rule is available in Maximum Offline. View both [ablation results](TABLES.md) and [original span policy](METHOD.md).

## Estimating transcription risk

The emitted word is the shared token across the two recognizers. Whisper word probabilities and Parakeet's minimum lexical subtoken probability are different signals. A common threshold on those values is poorly justified. We fit separate models for each recognizer.

* Align normalized reference and hypothesis tokens by Levenshtein opcodes. Mark an emitted word incorrect if an insertion or substitution affects any owned token. Pure deletions have no emitted label. A separate window label is positive for **any** edit, including deletions.
* Word features include local and adjacent logits, absolute confidence, duration per character, gaps, length, digits, word position and repeated spans. Window features add output density, minimum, mean, standard deviation, summed uncertainty, largest gap and acoustic features.
* Fit binary logistic regressions to each label using a slope penalty of 8 and an unpenalized intercept. Fit a second affine sigmoid on separate calibration speakers with slope penalty 1. The deployed probability is $\sigma(\alpha+\beta(b+w^\top z))$. Fit a separate ridge regressor for expected edit count. The latter is a point estimate.
* Review when the estimated error probability is at least $1/(4+1)=0.2$ under an illustrative loss of 4 for a missed error and 1 for a false alarm. The UI additionally marks low raw confidence, repetition, glossary aliases, timing anomalies and disputes. Changing the raw threshold affects those marks. It does not retrain the estimators.

The listening queue uses the same knapsack allocator with each cue's time as cost (minimum 250 ms). With fitted scores the benefit is the sum of estimated emitted error probabilities. This follows from linearity of expectation without assuming independent errors. An earlier one-point bonus per distinct non-low warning double counted some risks and performed worse on the exploratory lecture replay. The marks remain visible. Without fitted scores the queue uses summed raw uncertainty and that heuristic bonus. The listening simulation separates ranking whole recordings from this cue-level policy.

Single-model Fast can also use the same fitted estimates, without routing or a second installation. This applies to Tiny greedy or Parakeet with English selected, CPU int8 and denoising off. The recognizer output and timing are unmodified. Tiny word ECE was worse after fitting on the main test panel, even though its Brier score improved.

A signal-rich gap over 1.2 seconds, implausible timestamp or repeated phrase can be a real pause, noise or genuine repetition. Flags do not remove text. Empty decodes remain visible in the model inspector. No algorithm here detects every omission, especially speech rejected by VAD.

Fixed-evidence experiments isolate recognition choices from segmentation. Fitted probabilities can drift when the policy selects especially difficult inputs, when book speech is replaced by conversation, or when vocabulary biasing changes outputs. A calibrated pooled score need not be calibrated for every subgroup. Inspect ECE, Brier score, precision and recall together. A high score is never proof that an alternative is correct.

## Related work

* [Guo et al., On Calibration of Modern Neural Networks](https://proceedings.mlr.press/v70/guo17a.html) motivates post-hoc calibration on a separate set. The feature-based classifiers here use Platt scaling.
* [Confidence Estimation for Attention-based Sequence-to-sequence Models for Speech Recognition](https://arxiv.org/abs/2010.11428) motivates contextual error prediction beyond raw decoder probabilities. We use compact features exposed by both runtimes.
* [FrugalGPT](https://arxiv.org/abs/2305.05176) and [RouteLLM](https://arxiv.org/abs/2406.18665) study cost-aware cascades and learned routing in language models. This implementation uses paired speech edit counts and recording-wide CPU budgets. It does not depend on either framework.
* [Stable-ts](https://github.com/jianfch/stable-ts) focuses on Whisper timing and postprocessing. [Vibe](https://github.com/thewh1teagle/vibe) and [Buzz](https://github.com/chidiwilliams/buzz) offer local transcription applications. [WhisperX](https://github.com/m-bain/whisperX) provides batched decoding, alignment and diarization. Syllabraid's emphasis is a reproducible decision about **where to spend both decoder time and human listening time**, exposed as machine-readable evidence. These comparisons describe project scope. There was no controlled application-level speed contest.

The individual mathematical tools are established methods. The contribution to test and improve is their combination for offline ASR under two budgets, with frozen counterfactual measurements and a review workflow. No priority or novelty claim about the underlying algorithms is implied.
