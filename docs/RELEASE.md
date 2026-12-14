# Syllabraid 0.4.0rc1 · release decision

**Ready for an owner-authorized, explicitly labeled public beta.** The release is prepared locally. There is no GitHub release, PyPI upload, program submission or public service. No known code or redistribution blocker was found for the reviewed source and Python packages. This is a maintainer assessment with the limitations below.

## Draft GitHub prerelease

**Title** — Syllabraid 0.4.0 RC1 · Find passages worth a second listen

**Tag** — `v0.4.0-rc.1` on `main`. Mark as a pre-release. Both Python packages use PEP 440 version `0.4.0rc1`.

> Bring a transcript and choose how much audio to review. The offline planner shares context between nearby words and can reserve time per clip start. Use the new transcript-only checklist, or add a recording for playback and editing. The standalone library has no runtime dependencies.
>
> Start with `python -m syllabraid_proof --demo` from the extracted source. Try the app's credited 88-second recording without downloading a model. Upgrade in a new virtual environment. The full application now depends on the matching Proof package.
>
> On four complete English recordings, automatic scheduling covered 13.22% of reference edits at 5% playback versus 10.27% for lowest confidence first. It lost on one lecture. Exact scheduling with raw uncertainty was competitive with fitted scores. Human time savings remain untested. Please share synthetic examples of import or review problems, especially on Windows, macOS and assistive technology.

Attach the source ZIP, two wheels, two source distributions, facilitator kit and SHA-256 list. The full-history bundle is provided for owner review and repository restoration. Keep the private development workspace separate. Do not attach local job directories or benchmark inputs.

## Acceptance checklist

- [x] Continued the existing history from `7f83388`. The public source archive uses only the committed tree. Generated caches, local job folders, working audio and restricted evaluation references are excluded.
- [x] [Algorithm review](AUDIT-04.md), [proof and cost model](PROOF-MATH.md), [complete-recording results](RESULTS-04.md), frozen code provenance, negative findings and post hoc checks are documented. All earlier generated numerical reports regenerated unchanged. Scoring from saved 0.4 plans matched frozen records byte-for-byte.
- [x] Linux x86-64, CPython 3.12.14, 121 tests including installed-model checks. Ruff lint and format passed. Desktop and mobile-sized Chromium covered demo, offline ASR, checklists, import with playback, stale revision handling in server tests, save, resume and export.
- [x] Source-only frozen dependency sync in a fresh directory passed using cached packages. Pinned uv 0.13.15 launcher digests matched all five artifacts in [upstream release metadata](https://github.com/astral-sh/uv/releases/tag/0.13.15). This verifies hashes only.
- [x] Two builds from separate clean exports produced identical wheels and normalized source archives on the same Linux toolchain. Packaging checked with Twine 7.0.0 in strict mode. Fresh wheel and source installs exercised both demos, the six export formats and continuing to run Proof after removing the app. There is no overlapping file ownership.
- [x] Python already available and the Proof wheel already downloaded, one Linux run took 3.13 s for `python -m venv`, offline pip installation and the fictional example. Download, interpreter installation and human setup time are outside this measurement.
- [x] [Notices](../THIRD_PARTY.md) include demo, model, dataset and asset provenance. Exact sample bytes, concatenated demo and pilot PCM, references and pilot pair equality verified against LibriSpeech. No ASR weights or native runtime binaries are bundled in the project wheels.
- [x] Public PyPI JSON and Simple endpoints both returned HTTP 404 for [syllabraid](https://pypi.org/pypi/syllabraid/json) and [syllabraid-proof](https://pypi.org/pypi/syllabraid-proof/json) on 14 December 2026 UTC. This is no guarantee of registrability. Neither name was claimed.
- [x] [Voluntary pilot](../study/README.md), separate consent and analysis materials, [beta invitation](LAUNCH.md) and [program draft](CODEX-FOR-OSS.md) prepared. Timer tested with a controlled clock in an in-memory Chromium document. Direct file navigation was blocked by this cloud browser. No human measurements.
- [ ] **Required for publication** — owner authorization, destination repository and maintainer identity. Check attribution and author records, choose reporting contacts, confirm the intended public files, enable private security reporting and verify artifact hashes. No remote has been created here.
- [ ] **Required for PyPI** — recheck names and rights to the namespaces, create approved publishing credentials or trusted publishing, review the exact artifacts and publish the matching Proof version before the app. A project URL can be added once a public repository exists. Name conflicts require new metadata, lock, installation checks and builds. GitHub source and local wheels work independently of public index availability.
- [ ] **Needed for broader claims** — native Windows, macOS, RTX 5070 Ti, hosted Actions and screen-reader runs, plus real participant data for claims about time or final accuracy. Paid verification has mock coverage only. There are no signed native installers. These gaps do not preclude a candid Linux-tested source beta.

## Rebuild without publishing

Use Git, Python 3.12, uv and an empty destination. The local verification used uv 0.13.9 and setuptools 84.2.1. The app and Proof package are built from tracked HEAD rather than local build directories. Both use a fixed build epoch. Source tar metadata and gzip timestamps are normalized. Reproducibility on a different interpreter, compression library or OS is unverified.

```sh
uv sync --locked --all-extras
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync pytest -q
uv run --no-sync python tools/build_release.py dist/rc
uvx twine check --strict dist/rc/*
uv run --no-sync python tools/check_install.py dist/rc
git archive --format=zip --prefix=Syllabraid/ -o dist/rc/Syllabraid-0.4.0rc1.zip HEAD
git bundle create dist/rc/Syllabraid-0.4.0rc1.bundle --all
git bundle verify dist/rc/Syllabraid-0.4.0rc1.bundle
```

Use the original clean repository with only public-intended refs for a full bundle. Use `--offline` on both Python build helpers after caching dependencies. To rebuild the separate facilitator ZIP, prepare and verify inputs as described in [the study guide](../study/README.md), then run `python -m tools.pilot_kit runs/pilot dist/rc/Syllabraid-Pilot-0.4.0rc1.zip`. Use only pristine kit files. From the artifact directory verify `sha256sum -c SHA256SUMS-0.4.0rc1`. A checksum list detects corruption and needs an independently trusted source to authenticate downloads. The local candidate is unsigned.

Restore with `git clone Syllabraid-0.4.0rc1.bundle Syllabraid-restored`. Compare `git rev-parse HEAD` to the peeled tag and check `git merge-base --is-ancestor 7f83388 HEAD`. No publishing step is included in the workflow.
