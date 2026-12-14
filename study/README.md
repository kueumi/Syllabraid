# Voluntary proofreading pilot

**Prepared for a voluntary pilot.** No volunteers have been recruited or tested. This kit is a feasibility study, with two short English audiobook stimuli. It cannot establish a population effect for students, lecturers or accessibility users. Run a subsequent preregistered trial across long-form domains if feasible.

## Before recruiting

1. Obtain any required institutional review or exemption, establish data stewardship, agree on compensation and fill in the consent blanks. Do not recruit students you assess. Adults opt in privately, can stop or decline any question, and can use normal accommodations. Do not request medical details. Use private headphones at comfortable volume and permit breaks. No automatic recording, analytics, remote sessions or cloud services.
2. Two listeners independently check the supplied references against the audio, including names, omissions and unclear passages, **without either draft**. Reconcile before randomization, freeze hashes, document unclear spans and valid numeric or spelling variants. If references change, keep and report both the corpus and agreed scores. Do not silently normalize away genuine errors. Withhold reference files from participants.
3. Establish a fixed offline installation. Do not show benchmark claims. Give everyone identical practice with the app's separate demonstration. Teach both workflows, especially how to ignore incorrect suggestions. Supply the same device, volume controls, playback rate, breaks, draft text, export format and keyboard support. Keep the coordinator's timekeeping independent of the app. No names in the measurement file.
4. Use the four sequences below in randomly permuted blocks of four, with assignment concealed until each participant begins. Record assignment and deviations. Each person hears both tasks once, one in each workflow. Prespecify a feasible pilot size in complete blocks and a stopping date. Do not stop according to observed differences. Use variance estimates from a separate pilot to plan a confirmatory study and include additional recording groups for inference across content.

| Sequence | First period | Second period |
|---|---|---|
| 1 | A ordinary | B assisted |
| 2 | B assisted | A ordinary |
| 3 | A assisted | B ordinary |
| 4 | B ordinary | A assisted |

## Facilitator script

Read this aloud or provide an accessible written copy.

> You will edit two short draft transcripts. Please make each as faithful as possible to the words spoken. Keep repetitions and false starts. You can listen as much as you need. A suggestion may be wrong and you may ignore it. Do not guess a missing word. Finish when you would be comfortable giving this draft to a classmate, or when the six-minute time limit expires. You can stop at any point without a reason. We are testing the software.

For each period use **Import transcript** with the task WAV and matching JSON. Turn off **Start prioritized playback after import** in both conditions. Preload the task privately and reveal the editor at the start signal. The app requires no models for this step.

* **Ordinary** uses the ordinary JSON with scores omitted. Edit in the main transcript using playback, search, cue timestamps and the pencil. Do not use Proofread, the flags filter or any external aids.
* **Assisted** uses the assisted JSON. Begin by selecting Proofread. Use the initial 10% listening allowance with the default scoring and term setting. You can replay, skip, correct and confirm. You may then use the ordinary editor for as much of the remaining clock time as desired. The listening allowance does not end the task. Count waiting for the queue, decisions, replays and typing in the same wall clock as ordinary editing.

Measure elapsed time with an independent stopwatch from reveal to “finished” or six minutes. Include correction and navigation time, exclude consent, preloading, scheduled breaks and post-task export. Record pauses and timeouts separately. Save the last completed edits, then export TXT, using a random code and period only. Give the questionnaire after each period. Offer a break. Keep the coordinator unaware of reference errors during the session. Redact any identifying notes, delete the local job after confirming the private export and follow the consent retention schedule.

## Analysis plan

Use one row per participant-period in [observations.csv](observations.csv), leaving unanswered items blank. Keep exports and measurements outside the repository. The primary endpoint for feasibility is paired elapsed time to self-declared completion capped at 360 seconds. Report completion and timeout rates separately so that censoring is visible. Pair it with the final transcript WER difference against the frozen reference, plus net reference edits removed per measured minute. A faster session with worse final WER does not automatically support a benefit. An independent adjudicator blinded to method checks uncorrected and newly introduced meaning-changing mistakes, especially numbers, negations and names. The reference scorer gives net edit change, not a per-error correction history.

For each condition report median and quartiles of time, mean final WER, priority error counts, usability, mental effort, time pressure, frustration and confidence with sample sizes and missingness. Calculate within-participant assisted minus ordinary contrasts and participant bootstrap intervals within randomized sequences (10,000 draws, seed 31003). Inspect period and stimulus effects and report dropouts by order. A small feasibility sample warrants descriptive estimates only. A confirmatory study should prespecify a meaningful time reduction, a justified accuracy noninferiority margin and sample size with participants and recordings as crossed factors. Do not extrapolate from two audiobook passages.

## Stimulus provenance and scoring

The separate pilot kit includes task A (103.42 s, 286 draft words) and task B (101.545 s, 262 draft words). Both conditions receive identical timed Tiny output, with confidence stripped only for ordinary editing. Corpus references require the independent check above. See [source credits](ATTRIBUTION.md). To regenerate with the research checkout, follow docs/STUDY.md for the LibriSpeech download and 0.2 manifest. Command paths below are relative to the repository. Use a new destination for each build.

```sh
python -m benchmarks.proof.trial prepare data/LibriSpeech runs runs/pilot
python -m benchmarks.proof.trial score runs/pilot A private/P001-period1.txt
```

Copy only the two WAVs and matching draft files onto the test computer. The score command runs offline on the coordinator's computer with the references. Do not submit participant material to this repository.

## Coordinator checklist for 0.4

**Do not start recruiting from this kit alone.** Before approaching anyone, ask your institution’s research ethics board, IRB or human research protection office for a documented determination under the applicable jurisdiction. In the US, the [OHRP decision charts](https://www.hhs.gov/ohrp/regulations-and-policy/decision-charts-2018/index.html) can inform the discussion. Classification, exemptions, consent documentation, safeguards for student relationships, recording rights, retention and data protection requirements depend on the project and institution. Do not assume that open source or voluntary participation provides an exemption. Complete the contacts, compensation, accessibility arrangements, site, deletion and withdrawal details in [consent](CONSENT.md) and obtain approval where required. Keep any signed documents and code key separate. Never upload individual records to a public tracker.

1. **Prepare a private workspace.** The ZIP's `facilitator/` folder includes answers. Keep the kit with the coordinator. Verify SHA256SUMS. Transfer just the chosen period's WAV and JSON to an isolated participant account. Preserve [credits](ATTRIBUTION.md). Do not distribute the answer file, order list or future task to the participant. Use the same beta version and device in both periods. Complete an independent reference review and freeze the protocol, analysis, hashes and enrollment target first.
2. **Conceal the assignment.** In the extracted kit, `python pilot.py --blocks 2` generates a fresh random sequence list for eight places as an example. Generate once for the chosen size, retain privately, seal in order and reveal the next assignment at enrollment. Record withdrawals separately according to consent. A withdrawal request overrides analysis plans.
3. **Observe locally.** Open [timer.html](timer.html) in a permitted offline browser on a separate device. Run a dry check, disable sleep and keep the timer visible. Have a second stopwatch as backup. Never screen-record. Use Start at reveal, Finished when the volunteer declares completion. At the 360 s cap stop editing and preserve only saved changes. Press Pause only for external interruptions. Report pauses and deviations. Reload to discard the timer after privately recording values. If interrupted by a clock or device failure, mark the period invalid, keep a count, and do not invent times.
4. **Time accounting.** Select one dominant activity throughout. Listening includes repeat playback even during reading. Otherwise mark changing clip from a jump request until playback, typing for actual edits, navigation for searching and moving, reading for visible text review, and other for decisions or software waiting. Use this priority in ambiguous cases. Count every play onset including initial and repeated starts, and count repeat listens separately as a subset. Observer classifications are estimates. They partition active elapsed time once, without adding playback twice. Compare the total with the independent stopwatch. The app's queue budget measures scheduled playback only. Keep per-start charge zero, no custom glossary, English estimates enabled and priority off in the assisted arm.
5. **Score blind.** Keep code, sequence and period with the coordinator. Give the adjudicator randomly named exports stripped of condition and participant metadata, the stimulus and frozen references. Use the repository's locked research environment for `python -m benchmarks.proof.trial score PATH/TO/facilitator A PATH/TO/export.txt`. Use `B` for B. Compute the three count columns, then adjudicate meaning errors independently. Scoring normalizes NFKC, case, apostrophes, punctuation, symbols and whitespace before minimum word edits. Review numbers and negations by ear. Retain anonymized comments separately only with permission.
6. **Analyze privately.** Copy [observations.csv](observations.csv) outside the checkout. Use a unique random code per person, sequence 1–4, period 1–2, stimulus A/B, condition ordinary/assisted. Copy timer fields directly. Enter count columns as integers, optional meaning and [survey](QUESTIONNAIRE.md) scores as integers or blank. Use a short non-identifying deviation code or leave blank. Use `python pilot.py --observations PATH/TO/private.csv` in the kit. The script reports unadjusted within-person mean differences and descriptive condition, period and task summaries. WER is a fraction. Bootstrap resamples complete participant pairs within sequence, with percentile limits at 2.5% and 97.5%. It suppresses an interval unless every sequence has at least two complete pairs for that outcome. Keep incomplete periods visible and tabulate pre-task losses separately. Report missingness and limitations even if the direction is unfavorable. Keep small cells private. This tool is for feasibility, with no hypothesis test or correction-speed claim.

The full kit needs the source repository for the scoring command and the installed application for editing. The observer page and analysis helper require no model or API key. The analysis template is empty by design. No participant outcomes have been collected.
