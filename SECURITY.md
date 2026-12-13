# Security policy

The current 0.1.x line receives fixes. Please report issues privately using GitHub's **Report a vulnerability** feature if enabled. If unavailable, open a minimal issue requesting a private contact channel. Do not post exploit details, sensitive media, transcripts, account keys or full job folders.

## Local trust boundary

This is a single-user loopback service. Any local program running as you can potentially access its files. The service checks the Host header and requires a custom header for writes, but has no login. Never expose it to an untrusted network, shared host, public reverse proxy or unauthenticated port forward. A remote computer processes files on that computer. Use an isolated account and encrypted storage for sensitive material.

Use media you trust. Native codecs and downloaded models are not sandboxed. Avoid untrusted playlists, projects and model paths. Keep dependencies, browsers, drivers and system libraries updated. First run downloads uv with a pinned digest. Model installation contacts the repository in models.json or the pinned speaker download. Installed model directories and job checkpoints must be writable only by trusted users. Review data handling and obtain permission before recording speakers or sending audio off device.

Leave OPENAI_API_KEY unset unless using Hybrid. Supply it to the process through a secret manager or private environment variable. Never place it in a settings file, shared command line, issue, recording vocabulary or source control. Set provider-side controls as well. The app cannot guarantee the final amount billed by a third party. Rotate exposed keys immediately.

Local deletion removes the job directory, including audio, checkpoints and edited results. It does not erase exports, backups, original files on disk, temporary copies after a system crash or provider logs. The app does not encrypt files or promise forensic erasure.
