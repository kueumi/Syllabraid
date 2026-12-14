# Try the proofreading loop

The main app includes a real draft and audio. Installation requires Python packages, but **the demo and transcript import do not require any ASR weights**. After installation the review workflow runs offline.

1. Start Syllabraid and choose **Try the demo** beside Import transcript. A local copy opens with a ten-second playback budget and four prioritized clips. Turn off **Autoplay** for manual playback.
2. Replay the phrase near 00:45. The recognizer heard “Birk and Foster's”. The demo glossary suggests the name “Birket Foster”. Listen with **More context**, then edit the complete cue, retaining the possessive. Suggestions are never applied automatically. Other examples include “Latins” near 00:27 and “Lennils” near 00:35. The reference in [examples](../examples/proof-reference.txt) contains the corpus wording. Treat it as a guide.
3. Press **Ctrl+Enter** or **Cmd+Enter** to save and go to the new highest priority passage. Confirm a correct cue without editing or skip a clip. Both debit the planned duration. Only check the box about a corrected word when you want other occurrences of that exact original form prioritized. The editor preserves the recorded draft and timestamps.
4. Change **Budget** to 15 seconds and choose **Update queue**. This changes the total allowance, including already charged passages. The progress indicator counts scheduled seconds committed, not elapsed human time. Replays, manual navigation and typing take additional time. The key-term option doubles the weight of a fixed English vocabulary, numbers and supplied glossary matches.
5. Close the dialog to search the full transcript, listen at any timestamp, correct other cues or export. **Resume proofreading** retains local progress. Resetting progress keeps saved text edits. JSON exports retain original text alongside edits. Share a checked plain-text export if the original contains private information.

![Proofreading a short passage with a supplied glossary spelling](proof.png)

## A 45-second demonstration script

| Time | Show | Say |
|---|---|---|
| 0–8 s | Select **Try the demo** | “This is an existing 88-second draft. I have ten seconds of listening time.” |
| 8–18 s | Play the first passage at 45.5 s and choose **More context** | “The recognizer heard ‘Birk and Foster’s’. The glossary gives me a spelling to check.” |
| 18–31 s | Press **E**, change just the name to “Birket Foster’s”, save with Ctrl+Enter | “I chose the wording. The original timing is still here, and the remaining budget updates.” |
| 31–45 s | Close review, search **Birket**, export TXT | “The queue helped me choose where to listen. The rest of this transcript can still contain errors.” |

The ten-second queue contains four clips starting at 45.5, 59.1, 24.5 and 34.2 seconds in that priority order before any feedback. Replaying with context adds actual time. This sample uses the credited LibriSpeech recording and supplied glossary. It demonstrates a workflow only.

| Stage | Example |
|---|---|
| Machine draft | Mr. Birk and Foster's landscapes smile at one … |
| Evidence | 45.5–46.7 s, low confidence and an alias in the supplied glossary |
| After a reviewer accepts the spelling | Mr. Birket Foster's landscapes smile at one … |

## Your own transcript

Choose **Import transcript**. Leave the audio empty to get a temporary checklist. Save it locally as JSON or close to discard it. With a TXT file, check repeated phrases, glossary aliases and uncertainty markers at their line numbers. For a lecture, follow [the student walkthrough](LECTURES.md). Enter a per-start allowance to count clip changes against your budget. Keep it at zero for a pure listening cap.

Use **Import transcript** to pair a trusted recording with a UTF-8 JSON, JSONL, CSV, VTT or SRT file up to 16 MiB. Use a single chronological track with monotonically increasing starts and ends. The editor reflows words into cues. Subtitle word times are interpolated, with a heuristic order and no invented probabilities. For precise review, export word times and decoder confidence. Uncheck **Start prioritized playback after import** to go straight to ordinary editing. Paired material is stored in the local job directory like an ordinary recording. The server runs on the same computer as the app process.

For fresh speech recognition choose any local mode, then **Proofread**. The earlier **Start review** control still plays the original whole-cue queue where present. The new planner runs on top of the selected transcript. It does not invoke another decoder or paid verification.

## Keyboard

| Key | Action |
|---|---|
| R | Replay current audio |
| Space | Play or pause from the passage heading |
| E | Edit the cue containing the focal word |
| ← / → | Visit previous or next queued passage without committing |
| Ctrl or Cmd + Enter | Save or confirm, then update priorities |
| Esc | Close, with a prompt for unsaved edits |

Typing and caret navigation inside a text field use ordinary editing shortcuts. Use Tab or Shift+Tab to leave a field. If a browser blocks audio, use Replay.

<img src="proof-mobile.png" alt="Phone-sized dark mode showing a queue after one confirmation and one skip" width="300">

## Rebuild

From an activated development checkout with system FFmpeg, LibriSpeech dev-clean and Whisper Tiny installed, run `python -m benchmarks.proof.demo data/LibriSpeech`. This writes proof.flac and proof.json under syllabraid/web. The audio joins eight consecutive clips from chapter 1272-128104, 0000 through 0007, with 250 ms silence following each. The glossary examples are deliberate teaching aids. This is a demonstration, separate from the independent benchmark. See [credits and licensing](../THIRD_PARTY.md).

## Captioned public beta walkthrough

The [42-second MP4](https://github.com/kueumi/Syllabraid/releases/download/v0.4.0-rc.1-public-beta/Syllabraid-demo.mp4) is prepared for the GitHub prerelease. Before publication use the local handoff file. Keep [Syllabraid-demo.vtt](Syllabraid-demo.vtt) beside it and choose that subtitle track in your player. The video uses real UI captures with explanatory titles. Sound is limited to the sample at 17.4–22.39 seconds. Open the sample, select **Schedule → Exact · quality** and update. Inspect the first phrase, choose **More context**, change the name, save, search and export. The source is 88 seconds. The playback allowance is ten seconds. The video duration and actual review time are separate.

The audio and source wording are adapted from [LibriSpeech dev-clean](https://www.openslr.org/12/), © 2014 Vassil Panayotov, 1272-128104-0004, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The clip uses 44.86–49.85 s of the joined proof.flac with fades, resampling, captions and AAC encoding. See [asset notices](../THIRD_PARTY.md). The example shows a manually confirmed correction, without making a performance claim.
