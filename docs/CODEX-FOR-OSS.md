# Codex for Open Source · maintainer assessment

**Recommendation as of 14 December 2026 UTC — wait.** The repository is private. There is no verified external adoption, integration, issue workload or contributor history to support a claim that the project is widely used or critical. Preparing a release does not establish eligibility. No application has been submitted.

The [official program guide](https://developers.openai.com/community/codex-for-oss) specifically invites core maintainers and widely used public projects, with room to explain ecosystem importance even when those criteria do not fit. The [current application](https://openai.com/form/codex-for-oss/) asks for a public GitHub profile and public repository, role, name and ChatGPT account email. Review is rolling. Read [current terms](https://developers.openai.com/codex/codex-for-oss-terms) before submitting. Recheck fields and terms on the application date. The terms require a valid ChatGPT account and complete, accurate information. OpenAI may consider usage, ecosystem importance, maintenance, permissions and capacity, and may request proof of affiliation or control. Do not include confidential information. Any benefit is personal and nontransferable.

The program describes six months of ChatGPT Pro including Codex, conditional Codex Security access for eligible core maintainers with write access, and possible API credits for eligible maintenance workflows. These are discretionary. Do not promise them to contributors or rely on them for inference or volunteer activities.

## Case for consideration

* The useful contribution is a dependency-free, inspectable post-processing stage that multiple recognizers can feed. Its scheduler enforces a playback allowance, charges overlapping evidence once and can reserve a fixed cost for each start. The proof, small exhaustive checks and paired numeric records can be examined without running any model.
* Developers could connect existing ASR pipelines, subtitle editors or offline lecture archives. This is potential usefulness. No upstream adoption, first-in-field priority, human time savings, translation quality or universal WER gain has been demonstrated.
* Maintenance will include input schema drift, dependency and license updates for the optional app, correctness checks for the optimizer, accessible keyboard workflows, adjudication of regressions, privacy review and cross-platform releases. A documented owner and backup reviewer are still needed.
* Codex could turn minimal public reproducers into tests, review parser changes against supported schemas, compare release metadata and rerun deterministic reports. ChatGPT Pro could help synthesize anonymized maintainer notes, explain calibration failures and produce clear release notes. Where credits are granted and maintainers opt in, evaluate automation on public tutorials and CI failures only. Keep participant information, private transcripts, keys and unpublished reports out of hosted tools. Require human approval for merges and releases.

## Evidence to gather before applying

1. Owner authorizes a public repository and completes a public release with verifiable artifacts, license notices and private reporting channel. Verify applicant identity, eligibility, write access and actual maintenance responsibility.
2. Collect links to independent, permitted integrations or documented local deployments. Separate an author's example from third-party use. Record cited feedback with consent, public issue resolutions and specific gaps the project fills.
3. Keep a dated log of release cadence, triage, landed fixes, reviewer time and dependency work. If using download statistics, cite the source, time interval, automation caveats and lack of a unique-user denominator. No invented threshold, incentivized stars, telemetry or unsolicited nominations.
4. Publish reproducible failures and positive measurements. Link a real independent replication or consented aggregate human study when available. Explain the cost of maintaining the public interfaces and give an attributable example of where Codex would help.

## Private draft for the maintainer

Fill personal fields only on the official application. The current form may have no narrative field. Use this note only if the program requests context.

| Form field | Complete privately |
|---|---|
| First and last name | Actual applicant |
| Email | Address associated with the applicant’s ChatGPT account |
| GitHub username | Verified public profile |
| Repository URL | Canonical public repository after authorization |
| Role | Select primary or core maintainer only if accurate |

> I maintain Syllabraid, an Apache-2.0 project that turns existing transcripts into a prioritized, offline listening queue. We publish the scheduler, tests, numerical evaluations and limitations. It has an independent Python package and a separate local editor. The measurements concern reference discrepancies covered by scheduled audio. We have yet to establish an improvement in elapsed human editing time.
>
> My maintenance responsibilities include [verified tasks and links]. Independent use so far is [evidence with dates and limitations]. I would use Codex to reproduce compatibility issues, expand regression coverage, review package changes and check benchmark reports before release. I would use ChatGPT Pro to improve maintainer documentation and explain evaluation limits. Changes would pass automated checks and human review. The software runs locally without funded API usage.
