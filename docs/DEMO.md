# Try the proofreading loop

The main app includes a real draft and audio. Installation requires Python packages, but **the demo and transcript import do not require any ASR weights**. After installation the review workflow runs offline.

1. Start Syllabraid and choose **Try proofreading** below the drop area. A local copy opens with a ten-second playback budget and four prioritized clips. Turn off **Autoplay** for manual playback.
2. Replay the phrase near 00:45. The recognizer heard “Birk and Foster's”. The demo glossary suggests the name “Birket Foster”. Listen with **More context**, then edit the complete cue, retaining the possessive. Suggestions are never applied automatically. Other examples include “Latins” near 00:27 and “Lennils” near 00:35. The reference in [examples](../examples/proof-reference.txt) contains the corpus wording. Treat it as a guide.
3. Press **Ctrl+Enter** or **Cmd+Enter** to save and go to the new highest priority passage. Confirm a correct cue without editing or skip a clip. Both debit the planned duration. Only check the box about a corrected word when you want other occurrences of that exact original form prioritized. The editor preserves the recorded draft and timestamps.
4. Change **Playback budget** to 15 seconds and choose **Update queue**. This changes the total allowance, including already charged passages. The progress indicator counts scheduled seconds committed, not elapsed human time. Replays, manual navigation and typing take additional time. The key-term option doubles the weight of a fixed English vocabulary, numbers and supplied glossary matches.
5. Close the dialog to search the full transcript, listen at any timestamp, correct other cues or export. **Resume proofreading** retains local progress. Resetting progress keeps saved text edits. JSON exports retain original text alongside edits. Share a checked plain-text export if the original contains private information.

![Proofreading a short passage with a supplied glossary spelling](proof.png)

## Your own transcript

Use **Import transcript** to pair a trusted recording with a UTF-8 JSON, CSV, VTT or SRT file up to 16 MiB. Use a single chronological track with monotonically increasing starts and ends. The editor reflows words into cues. Subtitle word times are interpolated, with a heuristic order and no invented probabilities. For precise review, export word times and decoder confidence. Uncheck **Start prioritized playback after import** to go straight to ordinary editing. Imported material is stored in the local job directory like an ordinary recording. The server runs on the same computer as the app process.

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
