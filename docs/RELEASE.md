# Syllabraid 0.4.0 RC1 · public beta checklist

**Hold publication.** Owner authorization covers local preparation only. The intended repository is [kueumi/Syllabraid](https://github.com/kueumi/Syllabraid). The planned maintainer is @kueumi with Issues and private GitHub advisories. No repository, release, package entry, post or application was created externally.

## GitHub prerelease settings

Use title **Syllabraid 0.4.0 RC1 · Public beta**, tag `v0.4.0-rc.1-public-beta` at prepared main and [these release notes](../RELEASE_NOTES.md). Set pre-release true and latest false. See the [About description, topics and drafts](LAUNCH.md). No remote writes are part of this checklist.

The original local tag `v0.4.0-rc.1` remains at `f51dc1b`. Its 34 commits remain ancestors of the prepared version. The old tag is not the beta release target. Keep old private RC builds out of distribution. Both distributions still carry the requested, unpublished PEP 440 version `0.4.0rc1`. Use clean environments, verify the new checksums and never overwrite a published version.

Attach only the reviewed source ZIP, two wheels, two Python source archives, captioned walkthrough (MP4 and VTT), optional pristine pilot ZIP and the public SHA-256 list. Keep the complete Git bundle and owner checks separate. Never attach a raw working directory or cloud home folder.

## Acceptance checklist

- [x] Continued the existing history from `7f83388`. The public source archive uses only the committed tree. Generated caches, local job folders, working audio and restricted evaluation references are excluded.
- [x] [Algorithm review](AUDIT-04.md), [proof and cost model](PROOF-MATH.md), [complete-recording results](RESULTS-04.md), frozen code provenance, negative findings and post hoc checks are documented. All earlier generated numerical reports regenerated unchanged. Scoring from saved 0.4 plans matched frozen records byte-for-byte.
- [x] Linux x86-64, CPython 3.12.14, 137 tests including installed-model checks. Ruff lint and format passed. Desktop and mobile-sized Chromium covered demo, offline ASR, checklists, import with playback, stale revision handling in server tests, save, resume and export.
- [x] Source-only frozen dependency sync in a fresh directory passed using cached packages. Pinned uv 0.13.15 launcher digests matched all five artifacts in [upstream release metadata](https://github.com/astral-sh/uv/releases/tag/0.13.15). This verifies hashes only.
- [x] Two builds from separate clean exports produced identical wheels and normalized source archives on the same Linux toolchain. Packaging checked with Twine 7.0.0 in strict mode. Fresh wheel and source installs exercised both demos, the six export formats and continuing to run Proof after removing the app. There is no overlapping file ownership.
- [x] Python already available and the Proof wheel already downloaded, one Linux run took 3.07 s for `python -m venv`, offline pip installation and the fictional example. Download, interpreter installation and human setup time are outside this measurement.
- [x] [Notices](../THIRD_PARTY.md) include demo, model, dataset and asset provenance. Exact sample bytes, concatenated demo and pilot PCM, references and pilot pair equality verified against LibriSpeech. No ASR weights or native runtime binaries are bundled in the project wheels.
- [x] Public PyPI JSON and Simple endpoints both returned HTTP 404 for [syllabraid](https://pypi.org/pypi/syllabraid/json) and [syllabraid-proof](https://pypi.org/pypi/syllabraid-proof/json) on 14 December 2026 UTC. This is no guarantee of registrability. Neither name was claimed.
- [x] [Voluntary pilot](../study/README.md), separate consent and analysis materials, [beta invitation](LAUNCH.md) and [program draft](CODEX-FOR-OSS.md) prepared. Timer tested with a controlled clock in an in-memory Chromium document. Direct file navigation was blocked by this cloud browser. No human measurements.
- [x] [Security review](../SECURITY-AUDIT.md), [privacy data flow](../PRIVACY.md), [rights inventory](../LEGAL-INVENTORY.md) and [eight-language checks](LANGUAGES.md) completed locally. Recheck exact attached artifacts against the separate post-build verification record. A serious incident, unexpected binary, suspect credential or unresolved permission for any included item blocks distribution.
- [ ] **GitHub gate** — obtain explicit approval first. Create the empty repository without a generated commit. Configure secret scanning, push protection and private vulnerability reporting wherever available before pushing history. If a control requires visibility first, enable it on the empty destination where possible. Document unavailable settings. Push only main and the intended beta tag. Inspect all alerts and private reporting, run hosted CI and compare the source commit and download hashes before announcing. Never push a live endpoint, older tag or local configuration.
- [ ] **PyPI gate** — separate authorization, verify rights to both names and repeat the availability and advisory checks. Configure owner-controlled trusted publishing or project-specific credentials privately. Confirm the package URLs are live first. Review only each package's own wheel and tar.gz, publish matching Proof before the app and verify clean installs after each. Registration can be refused despite a 404. Stop on a name collision or unexpected existing version. Do not upload the source ZIP, study kit or research folders to PyPI.
- [ ] **Outreach gate** — obtain approval, test all public links and reporting channels, then follow community rules. Begin with one opt-in feedback venue and the bundled sample. No human research or direct recruitment without separate governance and consent.
- [ ] **Needed for broader claims** — native Windows, macOS, RTX 5070 Ti, hosted Actions and screen-reader runs, plus real participant data for claims about time or final accuracy. Paid verification has mock coverage only. There are no signed native installers. These gaps do not preclude a candid Linux-tested source beta.

## Rebuild without publishing

Use Git, Python 3.12, uv and an empty destination. The local verification used uv 0.13.9 and setuptools 84.2.1. The app and Proof package are built from tracked HEAD rather than local build directories. Both use a fixed build epoch. Source tar metadata and gzip timestamps are normalized. Reproducibility on a different interpreter, compression library or OS is unverified.

```sh
uv sync --locked --all-extras
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync pytest -q
uv run --no-sync python tools/build_release.py dist/rc
uvx twine==7.0.0 check --strict dist/rc/*
uv run --no-sync python tools/check_install.py dist/rc
git archive --format=zip --prefix=Syllabraid/ -o dist/rc/Syllabraid-0.4.0rc1.zip HEAD
git bundle create dist/rc/Syllabraid-0.4.0rc1.bundle --all
git bundle verify dist/rc/Syllabraid-0.4.0rc1.bundle
```

Use the original clean repository with only public-intended refs for a full bundle. Use `--offline` on both Python build helpers after caching dependencies. To rebuild the separate facilitator ZIP, prepare and verify inputs as described in [the study guide](../study/README.md), then run `python -m tools.pilot_kit runs/pilot dist/rc/Syllabraid-Pilot-0.4.0rc1.zip`. Use only pristine kit files. From the artifact directory verify `sha256sum -c SHA256SUMS-0.4.0rc1`. A checksum list detects corruption and needs an independently trusted source to authenticate downloads. The local candidate is unsigned.

Restore with `git clone Syllabraid-0.4.0rc1.bundle Syllabraid-restored`. Compare `git rev-parse HEAD` to the peeled tag and check `git merge-base --is-ancestor 7f83388 HEAD`. No publishing step is included in the workflow.
