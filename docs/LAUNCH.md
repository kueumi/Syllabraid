# Beta launch and feedback plan

Draft only. No message has been sent, event scheduled or integration agreed. Publish only with the owner’s approval and after the [release checks](RELEASE.md).

## Repository settings

**Destination** — [kueumi/Syllabraid](https://github.com/kueumi/Syllabraid), default branch main. Maintainer [@kueumi](https://github.com/kueumi). Use Issues for public bugs and private vulnerability reporting for security. No public email. Mark the release as a pre-release and leave latest stable unset.

**About** — Find transcript passages worth replaying within a listening budget. Offline proofreading for Whisper JSON, captions and timed drafts, with a local editor and a Python library.

**Topics** — transcription, proofreading, speech-to-text, speech-recognition, whisper, subtitles, webvtt, srt, accessibility, audio, offline, python, dynamic-programming, education

## Reddit launch post

**Title** — I built a local tool that picks which parts of a transcript to replay when you only have a few minutes

I maintain Syllabraid. I wanted to make a long, imperfect transcript easier to check when I couldn’t replay the whole recording.

In the sample, the transcript says “Birk and Foster’s.” The first suggested clip is around 45 seconds in. You can play the surrounding audio, compare a glossary spelling, change it to “Birket Foster’s” and export. Nothing changes until you edit it.

The public beta accepts Whisper JSON, SRT, WebVTT and other timed drafts. The Python planner runs offline without dependencies. The optional local editor adds synchronized playback. No speech model is needed to try either demo.

One limit worth knowing is that omissions may leave almost nothing to flag. In a small test on four full English recordings, the default queue covered 13.22% of reference edits with 5% of the audio, compared with 10.27% for lowest confidence first. It lost on one lecture. We haven’t measured whether people finish faster.

[42-second demo](https://github.com/kueumi/Syllabraid/releases/download/v0.4.0-rc.1-public-beta/Syllabraid-demo.mp4) · [Code and setup](https://github.com/kueumi/Syllabraid) · [Results and limitations](https://github.com/kueumi/Syllabraid/blob/main/docs/RESULTS-04.md)

If you try the sample, did the first clip give you enough context to make a decision? A description of where you got stuck would help. Please keep your own recordings and transcripts private.

## Developer introduction

I’m @kueumi, maintainer of Syllabraid Proof. If your ASR or caption tool already emits timestamps, you can turn those into a review queue without loading another recognizer. The Python library has no runtime dependencies. It returns time ranges, selected positions and reasons, and can charge for each playback start.

```python
from syllabraid_proof import analyze, load, plan

report = analyze(load("captions.vtt"))
for clip in plan(report, seconds=60, switch_seconds=1)["queue"]:
    print(clip["start"], clip["end"], clip["text"])
```

Caption times are approximate. For known English JSON with timed word confidence, try `language="en"` in analyze. The first integration question is whether your tool can seek to the ranges while preserving its own cue layout. [Adapters](https://github.com/kueumi/Syllabraid/blob/main/examples/proofread.py) · [API](https://github.com/kueumi/Syllabraid/blob/main/syllabraid_proof/README.md). A tiny fictional fixture for an incompatible export is especially useful.

## Voluntary beta invitation

Could you try one task in the [Syllabraid public beta](https://github.com/kueumi/Syllabraid/releases/tag/v0.4.0-rc.1-public-beta)? Choose **Try the demo**, replay the first passage, edit a word and check the TXT export. Stop whenever you like. You can use the supplied sample throughout. There is no signup or automatic feedback collection.

If you want to report a problem, [choose a feedback template](https://github.com/kueumi/Syllabraid/issues/new/choose) and include the beta version, OS, browser, task and what happened. Especially helpful are Windows installs, keyboard use and caption imports. Issues are public. No private audio, text, personal details or logs, please. Use [private reporting](https://github.com/kueumi/Syllabraid/security/advisories/new) for sensitive security issues. This is ordinary product feedback, separate from any research study.

## Where collaboration might help

| Community and source reviewed | Useful contribution before any announcement |
|---|---|
| [OpenAI Whisper](https://github.com/openai/whisper/blob/main/whisper/utils.py) and [faster-whisper](https://github.com/SYSTRAN/faster-whisper#word-level-timestamps) | Offer a tested local post-processing recipe for word timestamps and probabilities. Supply synthetic fixtures when answering a relevant existing discussion. The [adapter](../examples/proofread.py) takes the segment iterator directly. |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp/blob/master/examples/cli/cli.cpp) | Document millisecond offsets in JSON and where cue-only times lose precision. Avoid treating subword scores as word confidence. Contribute a minimal schema regression if an upstream change warrants it. |
| [Buzz](https://chidiwilliams.github.io/buzz/docs/faq) and [Subtitle Edit](https://github.com/SubtitleEdit/subtitleedit) | Test SRT/VTT handoff and identify losses in styling, original cue boundaries, overlapping speakers and confidence. Feed prioritized *time ranges* back into the original editor when exact subtitle layout matters. Syllabraid reflows cues. |
| University accessibility teams and open education practitioners | Compare the [lecture workflow](LECTURES.md) with [W3C transcript guidance](https://www.w3.org/WAI/media/av/transcripts/). Ask about observable barriers, speaker changes, equations and meaningful sounds. A queue cannot certify accessible media. |

These are community fit hypotheses. None implies partnership. Read project contribution rules first. Avoid general promotional issues, cross-posting, direct messages to strangers or using research participation as a marketing channel.

## A small, voluntary beta

1. Once authorized, start with a release-page invitation and one relevant opt-in community that permits tool feedback. Make clear who maintains it, how to report privately and that testing is optional. Prefer the supplied sample. Do not solicit personal recordings, credentials, identities or disability status.
2. Offer one task per tester. A student can check a glossary term. A caption editor can report lost timing. A developer can try a JSON fixture. A keyboard user can find, replay, edit, reopen and export a cue. A Windows tester can follow [the local checklist](WINDOWS.md). Support stopping without explanation. Use accessibility accommodations on request.
3. Ask for a voluntary bug or usability report with version, platform, workflow, expected behavior, what happened and one public reproduction. Offer a private contact route before outreach. Never require public disclosure. Consent to file a report does not grant permission to quote it. Formal participant recruitment, timing comparisons or systematic human research must follow the separate [study process](../study/README.md).
4. Triage weekly while inviting testing. First address lost work, unintended transfer or failed installs. Route sensitive reports privately per [SECURITY](../SECURITY.md). Next address inaccessible controls, broken imports and unusable queues. Reproduce with synthetic or licensed material, add a regression, link the fix and ask if the original example now works. Flag unsupported languages or tracks clearly.
5. At the next release, report counts of confirmed import formats, distinct reproducible failures, verified platforms, outstanding blockers and voluntary downstream examples. Do not count clones as people or summarize self-selected reports as a controlled trial. If little feedback arrives, improve the demo or ask one consenting integration maintainer what is missing.

## Decision after the first beta cycle

Prioritize fixes that remove a repeated barrier. Seek a second maintainer for releases and schema review. Move toward stable only after fresh installs, package upgrades, repeated session recovery and the declared platform matrix are verified. Direct human benefit claims require the separate controlled study. Keep weaker findings in the changelog.
