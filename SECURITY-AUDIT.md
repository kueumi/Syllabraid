# Syllabraid 0.4.0rc1 publication audit

**14 December 2026 UTC · prepared locally for @kueumi · publication on hold.** Scope covers the 34 original commits through `f51dc1b`, added preparation commits, local source and configuration, package builds, previous release artifacts, pilot materials, demonstration media and the rebuilt beta. The owner authorized preparation only. No live API spending, repository creation, publication or private user data collection.

[Privacy notice](PRIVACY.md) · [Legal inventory](LEGAL-INVENTORY.md) · [Reporting policy](SECURITY.md) · [Release checklist](docs/RELEASE.md)

## Decisions and evidence

| Priority | Observation and disposition |
|---|---|
| Release gate, corrected | Offline tracing initially observed internet socket attempts. An empty ONNX Runtime 1.32.0 process reproduced them with no audio. The previous opt-out after import was too late. Set ORT_DISABLE_TELEMETRY before native imports and disable Hub telemetry. Repeat traces found no internet socket attempts across 37 local calls. Results are platform-specific |
| Release gate, corrected | A pre-existing server API key could make paid verification available if a local caller selected Hybrid and consented. Now require a separate operator opt-in, own key, explicit upload consent and positive file budget. Recheck on resume. The local server must never be exposed or shared |
| No candidate exposure identified | Redacted scans and manual review found no suspected live credentials or personal contact details in the distribution. Historical generic CI paths, local launcher and study examples and a synthetic test placeholder have no authentication function. No real key was used to test. No matched values are printed here |
| File and service hardening | Host and origin checks, explicit write header, generic validation responses, cross-platform display names, upload length checks and rejection of symlinked job directories. Trusted local files only. No login, decoder sandbox or multi-tenant isolation |
| Dependency review | 54 PyPI releases checked including build backend, 538 locked hashes matched non-yanked registry files, no active published advisory returned by those version queries. CI uses read-only permissions, pinned action revisions and no persisted checkout credentials. No remote CI run in this session |
| Redistribution boundary | Release includes only original materials and the credited assets in the [inventory](LEGAL-INVENTORY.md). Hold any package containing unreviewed weights, academic audio, captions, unknown material or participant files. An unverified separate redistribution right is never treated as permission |
| Pending host controls | The destination has not been created. Secret scanning, push protection and private reporting cannot be enabled locally. Require maintainer authorization and the GitHub checks below before inviting users |

## Credential and publication checks

* Ran Gitleaks 8.30.1 with 100% redaction on Git patches across all refs. Also enumerated reachable objects with Git plumbing, read blobs, commits and tag messages, decoded compressed measurement files and scanned those contents independently. The original history had 559 reachable objects, including 365 blobs, 34 commits, 159 trees and one annotated tag. Original author and committer identities were a generic local development identity. Original history is retained without rewriting.
* Inspected reachable screenshot versions using Tesseract OCR and PNG text/EXIF chunk checks. Reviewed application and demo screens, media metadata, bundled source and sample references. Checked for private-key markers, contact and private path patterns, credentials in URLs and signed links. Old CI and placeholder paths are not operator home directories. OCR can miss small, obscured or graphical information.
* Opened ZIP, wheel and source-archive members without executing them, checked archive integrity and inspected unique payloads, including old builds and package metadata. Checked Git bundle tips against the preserved history. Release ZIP comes from tracked Git content, never the working directory. No working Git configuration, ignored caches, downloads, job directories, developer environments or credential files should be attached. Final counts and digests accompany the owner handoff outside the reviewed source tree.
* These checks target distributable files. They never require live credentials, account queries using a potential match or collection of the developer's unrelated home, browser profile or environment. A scan cannot prove absence. If a suspect value appears, quarantine the archive, privately identify its location without quoting it, revoke or rotate through its owner and recheck every copy. A real historical exposure overrides the preference to preserve history. Do not publish that bundle.

## Local application checks

* The browser uses loopback HTTP only. Host is limited to localhost or 127.0.0.1. Writes require the application header and matching origin when present. Responses set a same-origin resource policy, a restrictive content security policy, no framing, no sniffing, no referrer and no caching. Browser validation errors omit submitted bodies. Access logs are disabled in the launcher. The status API returns a readiness flag, never the credential.
* The browser import boundary requires a declared length and limits the request to 8 GiB for media routes, transcript data to 16 MiB and parsing to 200,000 positions. Settings, times, finite probabilities, chronological spans, glossary and edits are validated. Multipart parsing can spool to disk before the transcript limit. CLI media and decompressed content need adequate disk and RAM. Use trusted media only.
* Uploaded filenames are display labels. Persistent data uses generated job IDs and fixed file names. PyAV reads a local file handle with the protocol whitelist restricted to pipe. The application parses data formats, never evaluates transcript text, loads objects with pickle or uses user content as a shell command. GPU status uses a fixed argument list and removes the API-key variable from the child environment. Use a trusted executable search path and protect job and model directories from local writers.
* Text is escaped or assigned through text/value DOM APIs. Review edits preserve literal markup. CSV formula-prefix handling and subtitle escaping reduce downstream risks, without controlling third-party readers. Python adapters and research scripts are trusted code. Optional cloud results can only choose a numbered local alternative or abstain. Schema and ID checks reject invalid responses. The verifier receives no tools, execution privilege or key in its prompt. Untrusted speech could still influence the selected reading. Check the transcript.
* Hybrid uses a fixed HTTPS endpoint, no redirects or proxy inheritance and no automatic retries. A failed or invalid comparison keeps local evidence and its reservation. Consent cannot be enabled by a CLI settings file. The UI requires reconfirmation for a paid resume. There is no shared billing account, hosted API or maintainer key. See [the data flow and retention limits](PRIVACY.md).

## Offline and supply-chain measurements

Two 42-second isolated Linux CPU processes imported ONNX Runtime and called its runtime opt-out. The default control made four AF_INET connection calls. The pre-import opt-out control made zero. No traffic contents were recorded. These observations cannot identify the contents of the initial connection or establish a transcript disclosure. The post-fix speech runs removed the external Hub offline override, enabled no cloud mode and used installed model files. Linux syscall traces limited to connect/sendto/sendmsg with zero-length payload display found no AF_INET or AF_INET6 calls for 29 Base, Tiny, Base English and Parakeet cases plus eight Turbo cases. Chromium's sample and review checks recorded zero off-loopback page requests. These observations cover the exercised paths, not other platforms, a host that already initialized a runtime, browser extensions, custom adapters, downloads or future versions. Use network isolation for confidential jobs.

Inspected registry metadata for all historical lock revisions and both build declarations. For each PyPI name/version, compare lockfile SHA-256 values with non-yanked files from the version JSON endpoint and review its non-withdrawn advisory records. This is a dated check of published metadata. It does not cover every bundled native component, unpublished problem, permissive future pip resolution, OS, browser, GPU stack or upstream compromise. Prefer locked installs. Refresh on each release and inspect the actual native binaries before any desktop bundling. The model registry uses pinned revisions, speaker and bootstrap downloads have SHA-256 checks. There is no general verification of replaced model files after installation.

## Repeat before release

Run the Git and content checks in a private disposable directory. Keep reports redacted and outside every package. Include all current branches and tags plus decoded historical payloads, screenshots and archived builds. The commands below are the basic tools, with the additional object and media inspection described above.

```sh
git fsck --full
git rev-list --objects --all
gitleaks git --redact=100 --no-banner --log-opts="--all --full-history" .
gitleaks dir --redact=100 --no-banner path-to-private-unpacked-review
uv sync --locked --all-extras
uv run --no-sync pytest -q
```

Repeat the [language check](docs/LANGUAGES.md) with models already installed and, on Linux, run its Python command under `strace -f -s 0 -e trace=connect,sendto,sendmsg`. Use a fresh account with no API key, record only connection metadata and review any nonlocal destination before proceeding. Follow [the packaging checks](docs/RELEASE.md) for clean builds and independent installs.

After separate authorization, create the empty destination, enable GitHub **Settings → Code security → Secret scanning** and **Push protection** wherever available, and **Private vulnerability reporting**. Verify availability and actual state in the repository. Enable before the first history push where possible. Check [GitHub's guidance](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection) for plan and visibility constraints. Review all alerts, verify the private contact route and rerun checks on the exact proposed release commit and downloadable hashes. If a serious privacy, security or redistribution issue is unresolved, withhold distribution. Check the owner handoff for post-build results. These are engineering checks, not a penetration test, legal opinion or guarantee of security.
