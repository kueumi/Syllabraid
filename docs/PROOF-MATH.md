# A listening budget for imperfect transcripts

A reviewer with 30 seconds to check a lecture should hear passages that are both suspicious and understandable. Picking the 30 least confident words ignores how long they take to play. Charging a full context window for every word wastes time when several words share a passage.

[Portable implementation](../syllabraid_proof) · [Scoring protocol](PROTOCOL-03.md) · [Evidence](PROOF-RESULTS.md) · [Reproduction](PROOF-STUDY.md)

## What gets valued

Let an emitted position be the unit of review. The hidden counts at position $i$ are substitutions, insertions and reference deletions. A reference deletion is attached to the following word, or to the final word for a trailing deletion. Several deletions can share a position. An omitted passage without any neighboring transcript is invisible to this model.

For a general decision problem let $q_{ie}$ be the probability that a reviewer actually identifies and corrects an error of class $e$ conditional on its presence and enough listening context. Let $u_{ie}$ reflect its importance and $N_{ie}$ be its count. The ideal benefit of hearing the position is

$$v_i = \sum_e u_{ie} q_{ie} \mathbb E[N_{ie} \mid x_i].$$

This formulation assumes a fixed conditional success rate for a given class and position, independent of the rest of the schedule. Human success rates are unknown. For the simulation set them to one, with equal importance in the primary comparison. Linearity of expectation permits dependencies among errors. If fatigue or cross-passage reasoning changes the payoff, the additive objective is only an approximation.

### Risk from one recognizer

The optional profile uses English read speech. Previous 0.2 test data became development material for this release. Fit on its 1,000 excerpts, recalibrate on the 400 disjoint fit and calibration excerpts, never using the new panel. Pool both recognizers without an engine identifier. See [training](../benchmarks/proof/learn.py) and [portable evidence](../syllabraid_proof/risk.py).

* $p_E$ estimates whether an emitted word is wrong. $p_{I|E}$ estimates insertion conditional on that event. Use $p_I=p_E p_{I|E}$ and $p_S=p_E-p_I$.
* $p_D$ estimates the presence of at least one nearby deletion. Multiply by the mean positive deletion count in fitting, $m=1.30095$. The local count estimate is $p_E + m p_D$. This assumes constant conditional multiplicity. The emitted term approximates at most one edit per word. A hyphenated surface form may normalize to several tokens, so the sum can differ from WER event counts.
* For each head, standardize with fitting means and scales, replace zero scales with one and clip to ±4. Minimize summed binary log loss plus $8\lVert\beta\rVert^2/2$ with an unpenalized intercept. Fit a second intercept and slope on held-out calibration logits with slope penalty $s^2/2$. Use the resulting sigmoid at inference. Out-of-domain numerical calibration is an empirical question. Report ten-bin absolute calibration error and Brier loss.
* Features include decoder confidence, its smoothed log odds, immediate neighbor confidence, local average confidence, character count, duration, per-character time, adjacent gaps, numeric content, endpoint indicators and local repetition. For a cheap contextual signal use $\log[(1+C(w_{i-1}))/(1+C(w_{i-1},w_i))]$ over the last 15 positions. It signals uncommon continuations without another neural model. This short-history proxy does not understand meaning.
* Optional 20 ms audio frames use log levels from a thinned PCM waveform. Add within-word mean and variation, level change from the previous 400 ms and level in the preceding gap. This is neither speech recognition nor a detector of every missing utterance. The text-only ablation refits all heads without these four features.
* Absent word confidence or approximate cue times produce null probabilities. For review order only, fall back to the larger of 0.01 and raw uncertainty, or 0.15 without a confidence, with 0.08 for each of four warnings (unusual timing, local repetition, long preceding gap, alias). These are heuristics that can prioritize an odd sentence. Do not treat them as calibrated evidence.

The **optional** priority weight is $1+\alpha L_i+\gamma D_i$. Here $L_i$ indicates a task term, number or glossary hit and $D_i$ indicates disagreement. For external alternatives compare normalized tokens within ±0.6 s. Missing or different local readings are flagged. Only actual nearby alternatives or supplied glossary spellings can be displayed as suggestions. The app can instead use preexisting ASR dispute flags. The main study disables both weights. A fixed vocabulary proxy only approximates semantic importance. It will miss many names and important everyday words.

For an explicit report of a corrected focal word, the next queue multiplies benefits at other occurrences of that normalized form by $1+c/(2+c)$, where $c$ is its count of confirmed corrections. The multiplier saturates below two to limit runaway reinforcement. This is a user preference heuristic, with no recalibration or claimed human benefit. Editing a whole cue does not imply every token was wrong. Reviewed or skipped positions get zero future benefit. Only original evidence drives subsequent scoring.

## Exact accounting for overlap

Use half-open intervals $I_i=[a_i,b_i)$ in 100 ms ticks. Pad word times on both sides by 0.4 seconds by default, round outward and clip to the whole-tick recording support. The final sub-tick tail is outside that support. Give zero-duration tokens at least one tick. Require nondecreasing starts and ends in the same ordering. Reject nested spans, which can occur with multiple simultaneous speaker tracks.

For budget $B$ whole ticks, solve

$$\max_S \sum_{i\in S} v_i \quad\text{subject to}\quad \left|\bigcup_{i\in S} I_i\right|\le B,\qquad v_i\ge0.$$

Full intervals covered incidentally are also credited once. An optimum can include all such positions for free. This is a listening objective. A human may miss the error even after hearing the interval.

Let $F_i(c)$ be best value through position $i$ at capacity $c$, and $T_i(c)$ best value constrained to include $i$. Let $h_i=b_i-a_i$ and $d_i=b_i-\max(a_i,b_{i-1})$, with previous endpoint zero initially. Use $F_0(c)=0$, $T_0(c)=-\infty$ and negative capacities infeasible.

$$T_i(c)=v_i+\max\{F_{i-1}(c-h_i),\ T_{i-1}(c-d_i)\}$$

$$F_i(c)=\max\{F_{i-1}(c),T_i(c)\}.$$

**Proof.** Both transitions are feasible. A full interval costs at most $h_i$ more. If its immediate predecessor is present, monotone endpoints make its incremental cost exactly $d_i$. Conversely, take a best solution ending at $i$. If no earlier selected interval overlaps $I_i$, deleting it frees $h_i$ ticks, and the first transition attains at least that solution's value. If an earlier selected interval $I_j$ overlaps, its union with $I_i$ contains every intermediate interval, including $I_{i-1}$, by monotonicity of both endpoints. Insert the predecessor at zero additional cost if needed. Nonnegative value prevents any loss. Removing $i$ now frees exactly $d_i$ ticks, so the second transition suffices. The two cases prove the recurrence by induction. A full-cost transition can conservatively overcharge an overlap, but that situation is always covered by the second case. Zero-value positions and individually infeasible positions may be omitted first. The remaining intervals are still monotone.

The guarantee concerns the stated discretized additive problem with supplied values. Floating-point roundoff can break numerical ties. It gives no guarantee for real-valued continuous time, true errors, relevance to a particular user or total labor. The reference-count oracle uses this same solver with actual edit counts per anchor. A test compares against all subsets for 300 small seeded cases including tied endpoints and zero values.

**Cost.** Two rolling arrays and one byte of traceback per position and capacity give $O(nB)$ time, $O(B)$ score memory and $O(nB)$ traceback bytes plus Python object overhead. An explicit exact request above the cell limit fails clearly. Auto uses a greedy approximation beyond eight million cells. It sorts by standalone value per padded tick, then tests each clip against the true marginal union cost using its chosen predecessor and successor. Sorted-list insertion can be quadratic in the worst case. There is no approximation ratio claimed. The shortcut for all individually feasible intervals fitting together is exact.

The output merges touching intervals and orders blocks by reward per playback second. Skips and confirmations both debit the completed block. Replanning charges any repeated context in the new plan again. A budget constrains the scheduled audio, not untracked replay or manual seeking. The implementation reports a separate illustrative workload

$$\widehat W = |\cup I_i|/10 + s\,K + t\sum_{i\text{ covered}}(p_{E,i}+m p_{D,i}),$$

with $K$ merged blocks, setup time $s$ per block and typing time $t$ per expected edit. Defaults of one and four seconds are user-adjustable placeholders. They have no empirical status. This version does not optimize that estimate. Optimizing it before measuring actual task times would substitute guessed behavior for the recorded playback cost. A [voluntary pilot](../study/README.md) is needed.

## Research context

[Confidence estimation for attention-based speech models](https://arxiv.org/abs/2010.11428) motivates separating recognized-token evidence from actual correctness. [Whisper](https://arxiv.org/abs/2212.04356) and [Distil-Whisper](https://arxiv.org/abs/2311.00430) motivate keeping a competitive single-pass path. [Updated Corpora and Benchmarks for Long-Form Speech Recognition](https://arxiv.org/abs/2309.15013) motivates explicit handling of recording and transcript boundaries. The implementation explores simple transferable features and overlap-aware scheduling. It makes no priority claim over existing work in confidence estimation, knapsack optimization or active learning.

## 0.4 extension · a fixed time cost per clip

A player can continue over a short gap if doing so is cheaper than stopping and starting again. In addition to the audio ticks, reserve a fixed integer cost $s$ for each start, including the first. This parameter is optional and defaults to zero. The new hard constraint on a set of played blocks $P$ is

$$\sum_{[l,r)\in P}(r-l+s) \le B.$$

The objective still credits only complete evidence intervals. For a fixed selection of positions, begin with its merged audio blocks. For any gap of $g$ ticks the two alternatives are to play through it for $g$, or to interrupt playback for $s$. Each choice is independent because the cost is constant and the recording order is fixed. The minimum feasible charge is the sum of the selected union lengths, plus $s$ for the first block and $\min(g,s)$ for each successive gap. An empty selection costs zero.

This equals the length of the union after changing every interval to $[a_i,b_i+s)$. The synthetic tails can extend past the recording. Both endpoint orders are preserved. Thus the same dynamic program optimizes this objective exactly. Subtract $s$ from each merged right endpoint before playback. This implements bridging at ties and includes any positions incidentally covered by the bridge. Conversely, any feasible playback schedule induces a selection whose minimum charge is at most its actual charge. So no arbitrary gap playback can beat the extended-interval optimum for these fixed values and costs. See [implementation](../syllabraid_proof/intervals.py) and [independent playback mask tests](../tests/test_budget04.py).

The cap rounds down to whole 100 ms ticks with a small numerical tolerance. The per-start cost rounds up. Example with 1 s starts and 5 s total, listening to [0,1), [1.5,2) and [5,6) separately would cost 5.5 s. Playing [0,2) and [5,6) costs exactly 5 s. It includes 0.5 s of extra audio and one fewer interruption.

This result does not extend to jump-distance penalties, uncertain context needs, variable reading speed or fatigue. Priority order after selection still uses playback density. A prefix of this order need not be optimal at a smaller budget. Every new plan is conditional on prior charges, including repeated context. The greedy approximation also uses the extended costs but has no optimality bound. Positive switch cost replaces the illustrative setup allowance, avoiding double charging. No duration for a human action has been inferred from this model.
