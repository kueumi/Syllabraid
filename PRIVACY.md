# Syllabraid privacy notice

**Local software · public beta candidate · 14 December 2026**

Syllabraid has no hosted account, usage reporting, automatic error reporting, advertising, third-party scripts or hosted fonts. The maintainer receives no copy of your work through the software. Your computer, any cloud VM you use, package registries, browser, backups and optional service providers have their own data practices.

## Choose where your data goes

| Action | Information handled and destination |
|---|---|
| Standalone planner | Reads the text or explicit files you supply. The library uses memory and returns results. CLI output goes to the terminal or an explicitly named file. No network or audio required |
| Install software or models | The OS and installer may contact GitHub, Astral, PyPI, Python distribution hosts, Hugging Face or their delivery networks. They may see IP, request metadata, package or model identifiers. No job is required. Install models before disconnecting |
| Import a transcript without audio | Your browser sends the draft, settings and any glossary to the loopback process. Multipart parsing can create temporary files. No persistent application job. Downloaded checklists remain wherever saved |
| Pair audio or transcribe locally | Audio and supplied data go to the process on the machine running the server. Local files contain the display name, audio, timestamps, alternatives, text, glossary, settings, edits and progress. Jobs can contain anonymous speaker turns. No automatic external verification |
| Offline Python transcription | Uses temporary audio and checkpoints. Normal cleanup occurs on return or handled failure. You control any returned data, file copies or custom callbacks |
| Optional paid Hybrid | Sends disputed speech and text to OpenAI over HTTPS only if enabled and authorized as described below. Subject to the user's own API agreement and provider policies |
| Share feedback or a study result | No built-in submission. GitHub issues are public. Share synthetic reproductions only. The voluntary study has its own consent and retention process |

## Keep the app private

Run it on your own machine. The GUI listens on 127.0.0.1. A remote shell or cloud VM still processes and stores files on that remote machine. Do not forward the port, publish a preview or offer the app as a shared service. Other local users or programs may be able to reach it. Use an isolated account, appropriate access controls, trusted media and encrypted storage. Install before offline use. For sensitive work, remove network access and run in a fresh process. Import Syllabraid before ONNX Runtime. The app opts out of runtime telemetry at initialization. It cannot undo what a host process already initialized.

The default working directory is `~/.syllabraid` or `%USERPROFILE%\.syllabraid`, overridden by `SYLLABRAID_HOME`. Data is unencrypted. Job files remain until you delete the job. The original upload is normally removed after conversion, while the WAV remains. Failed or interrupted jobs may retain the original. Delete from the library after cancelling active work. Remove separate exports, terminal history, temporary files, sync copies and backups independently. Local deletion cannot erase provider records or guarantee erasure from storage media.

**Editing a cue does not redact the JSON.** It can retain earlier text, competing words, dispute details and a glossary. Review a fresh plain-text export before sharing. Treat Markdown, CSV, subtitle players and terminal output as untrusted content in other applications. Avoid spreadsheets with automatic formulas and remote content.

## Optional paid verification

Default processing is local. An API key by itself leaves paid processing disabled. Do not put a key in the browser, CLI flags, files in this repository, application settings, prompts, glossary or transcript. The operator must set `SYLLABRAID_ENABLE_CLOUD=1` and supply their own `OPENAI_API_KEY` using a private process environment or secret manager. Select Hybrid, consent to upload and choose a positive per-file USD allowance. CLI users pass `--mode hybrid --budget 0.25 --consent` as an example. On resume, confirm again or use `resume JOB_ID --consent`. Disable the opt-in and remove the key from the environment, then restart when finished. Never use a maintainer-provided key or share a running key-enabled instance. No ChatGPT account, subscription or login session is used.

For up to ten disagreements in a retried window, one request may include the continuous 16 kHz mono PCM span from the earliest to latest dispute with up to 0.65 s padding at each end. It can contain other speakers and intervening speech. Both complete candidate readings for that window, source labels, rounded word confidence, dispute numbers, options, relative timing, up to 240 preceding characters and the short hotword terms may accompany the audio. The separate review glossary, filenames, whole job, speaker embeddings and saved edits are not separate request fields. Any of their contents spoken aloud or repeated in the sent text may still be present.

The server sends a bearer credential to the fixed OpenAI Responses endpoint, with redirects and environment proxies disabled. It requests `store=false`. This does not promise zero retention. Review [provider data controls](https://developers.openai.com/api/docs/guides/your-data), account eligibility, pricing and transfer rules before use. Locally recorded outcomes include choices, confidence and estimated cost. Billing estimates are not a provider-side spending cap. Use independent account controls. This release tested only mocked verification.

## Responsibilities and contact

Get necessary recording, processing, retention and sharing permissions, including for other speakers. Check local law, institutional policy and any duties concerning biometric or sensitive information. Cloud processing may require additional authorization. Review consequential outputs manually. This notice is not legal advice. For public feedback use the planned [Issues page](https://github.com/kueumi/Syllabraid/issues). To report a privacy incident follow [SECURITY.md](SECURITY.md) privately. No sensitive evidence belongs in public issues.
