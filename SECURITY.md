# Security policy

The current 0.3.x line receives fixes. Please report issues privately using GitHub's **Report a vulnerability** feature if enabled. If unavailable, open a minimal issue requesting a private contact channel. Do not post exploit details, sensitive media, transcripts, account keys or full job folders.

## Local trust boundary

This is a single-user loopback service. Any local program running as you can potentially access its files. The service checks the Host header and requires a custom header for writes, but has no login. Never expose it to an untrusted network, shared host, public reverse proxy or unauthenticated port forward. A remote computer processes files on that computer. Use an isolated account and encrypted storage for sensitive material.

Use media you trust. Native codecs and downloaded models are not sandboxed. Avoid untrusted playlists, projects and model paths. Keep dependencies, browsers, drivers and system libraries updated. First run downloads uv with a pinned digest. Model installation contacts the repository in models.json or the pinned speaker download. Installed model directories and job checkpoints must be writable only by trusted users. Review data handling and obtain permission before recording speakers or sending audio off device.

Leave OPENAI_API_KEY unset unless using Hybrid. Supply it to the process through a secret manager or private environment variable. Never place it in a settings file, shared command line, issue, recording vocabulary or source control. Set provider-side controls as well. The app cannot guarantee the final amount billed by a third party. Rotate exposed keys immediately.

Local deletion removes the job directory, including audio, checkpoints and edited results. It does not erase exports, backups, original files on disk, temporary copies after a system crash or provider logs. The app does not encrypt files or promise forensic erasure.

The Python transcription API uses temporary local storage and rejects Hybrid. It only calls adapters explicitly supplied by the application. Treat adapters and custom reconciliation callbacks as trusted code. A review glossary remains in settings and may contain names. Edited exports in JSON retain the original readings, even if visible words are redacted. Use a reviewed plain-text export for sharing when that distinction matters.

Benchmarks are an independent workflow. They persist references, audio and raw hypotheses in local working directories. Do not publish those directories or use them with confidential recordings. The committed numerical data comes from public research material.

Uploaded transcript pairs are converted into local jobs with original words, confidence values and optional uncertainty reasons. The review cache, cue edits, counts and feedback about corrected terms remain in that job directory until deletion. JSON exports can contain all of these personal details. No usage analytics or study participation is built in. Keep data in a private user account. Imports are for trusted local material, with a 16 MiB timed transcript limit in the UI. The application does not constrain recording size or fully isolate decoder processes. Use trusted sources and check available disk space before starting long recordings.
