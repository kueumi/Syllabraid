# Contributing

Use Python 3.12 and run the following from the checkout.

```sh
uv sync --locked --all-extras
uv run --no-sync pytest -q
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
```

With FFmpeg on PATH the test suite generates six media formats. The normal application uses PyAV and needs no FFmpeg executable. Optional integration tests require installing models first.

```sh
uv run --no-sync syllabraid install tiny base.en parakeet speakers
SYLLABRAID_REAL=1 uv run --no-sync pytest -q
```

For a manual browser smoke test, run the GUI with a disposable library and Tiny, Base English and Parakeet installed. In a separate environment with Playwright and Chromium run `python tests/browser_smoke.py`. It creates and edits two sample jobs and checks single-model review on loopback. The default port is 8765. Override with SYLLABRAID_TEST_PORT. Format the frontend with Prettier 3. No Node build is required.

Include typed interfaces, a regression test and concise user-visible documentation. For recognition changes, publish the exact model revisions, training/development split, hardware, paired error counts and additional runtime. Freeze settings before inspecting a new evaluation set. Retain failures and negative results. See the [adaptive study](docs/STUDY.md) and [legacy protocol](docs/BENCHMARKS.md). The release test split has already been inspected. Treat it as a regression suite for future work and reserve a fresh split for new claims. Never commit model weights, API keys, private recordings, personal logs or benchmark transcripts. Use the sample or appropriately licensed public inputs.

Contributions are accepted under Apache-2.0. Identify modified third-party material and preserve notices. Review [security reporting](SECURITY.md) before filing a public issue.

## Proofreading development

Run `pytest -q tests/test_proof.py tests/test_proof_study.py tests/test_proof_session.py` for the portable library, benchmark integrity and local editor. Follow [the reproducibility guide](docs/PROOF-STUDY.md) to rebuild the numeric reports offline. Test both package builds in separate environments. For browser checks, start a disposable server on port 8767 and run `python tests/browser_proof.py` with Playwright and Chromium. This test needs no model weights. Do not commit personal recordings, filled consent forms, test responses or per-person measurements. All published evaluation panels are now regression data.

### Good first changes

Start with a six-line synthetic import fixture, a keyboard-only demo check or a clarified unsupported format. Discuss scope in the issue first. Use the proofreading feedback template for lost context, unclear priorities or barriers. When changing a parser, specify timestamp units, de-duplication, uncertainty fields and how missing data behaves. Include a test where confidence is absent. For the standalone workflow no ASR installation is needed.

```sh
python -m syllabraid_proof --demo
python -m pip install pytest
python -m pytest -q tests/test_proof.py tests/test_import04.py tests/test_budget04.py
python -m benchmarks.full.report
```

Contribute original material or identify its license and attribution. Keep participant records outside the repository, including local branches. For scheduling changes, test against playback masks, report any approximation and show budget accounting including start costs. Follow the [full-recording protocol](docs/PROTOCOL-04.md) for controls on data reuse. Use [release verification](docs/RELEASE.md) from a committed, clean tree. The application now requires the same-version standalone package. Keep both version constants, metadata and the lockfile in sync.
