# Beta launch and feedback plan

Draft only. No message has been sent, event scheduled or integration agreed. Publish only with the owner’s approval and after the [release checks](RELEASE.md).

## Announcement draft

> **Have a transcript already? Try a ten-second review queue.**
>
> Syllabraid Proof reads a local transcript and suggests passages worth another listen. Bring Whisper JSON or captions, set a playback budget and inspect the timestamps and reasons. It runs in Python without downloading a recognizer. A separate local app plays the clips and saves corrections. Plain text gets line-level prompts.
>
> We are looking for reproducible feedback on importing real formats, deciding whether a clip has enough context, and navigating the editor with a keyboard. Start with the bundled, credited recording or the fictional command-line demo. No sign-up or recording upload is needed.
>
> The project measures coverage of reference discrepancies. We do not know yet whether people finish faster or make better corrections. The evaluation includes failures and the scheduler’s limits. Please keep personal files private.
>
> [Release and quick start] · [Evidence] · [Feedback template]

Replace the three placeholders only once the canonical public links exist.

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
