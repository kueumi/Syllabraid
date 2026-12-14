# Check a lecture before relying on it

Suppose you have a lecture recording, an imperfect Whisper JSON transcript and two minutes before a study group. Obtain permission, confirm course policies and keep the files on an approved machine. On a remote host, the processing and saved copy live there.

1. Start the app and choose **Import transcript**. Select a single timed transcript and its recording. If your instructor provides only VTT captions, expect approximate timing. Leave the recording out for a temporary checklist. Plain notes get line numbers only.
2. Use the [sample dictionary](../examples/linear-algebra.txt) or paste one term per line. For example, enter `eigenvalue | eye gen value`. Use the vertical bar to separate a spelling from possible readings. A glossary adds evidence and priority. It cannot verify the correct equation.
3. Choose a **Budget** of 120 seconds, **Per start** of zero for audio alone, and **Prioritize key terms**. Update the queue. For short passages that need context, press **More context**. For a slower workflow, try two seconds per start within the same cap. The overhead is a personal allowance, without a measured default.
4. Check signs, numbers, superscripts, units and names against the lecture and slides. Listen before changing a word. If “x squared” is missing after a pause, a neighboring highlight may be the only clue. Review important passages outside the queue. No risk score certifies mathematical meaning or full coverage.
5. Use **E** to edit, Ctrl or Cmd + Enter to save, and **R** to replay outside a text field. Autoplay can be turned off. Close review and search for repeated names. Export TXT for reading or VTT for timed captions. The app reflows cues. Check line breaks and timing in a subtitle editor before publishing. Review speaker labels, meaningful sounds and visual information separately for accessible alternatives.

### No model download

From the source root, try the fictional example and the actual sample draft.

```sh
python -m syllabraid_proof --demo
python -m syllabraid_proof syllabraid/web/proof.json --seconds 10 --summary
syllabraid-proof lecture.json --seconds 120 --glossary examples/linear-algebra.txt --importance 1 --summary
```

The third command uses your own file after installing Proof. With only audio, see [local transcription](TRANSCRIPTION.md). For a new English lecture, try a single model first. The earlier adaptive lecture experiment lost to Tiny on caption disagreement. Share only authorized outputs. Edited JSON includes the original words.
