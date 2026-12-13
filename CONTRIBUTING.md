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
