"""Coordinator dry run with a controlled browser clock. Never records volunteers."""

import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page()
        page.clock.install(time="2026-01-01T00:00:00Z")
        page.goto("about:blank")
        page.set_content(Path("study/timer.html").read_text(encoding="utf8"))
        page.clock.pause_at("2026-01-01T00:01:00Z")
        assert page.is_disabled("#start")
        page.check("#consent")
        page.click("#start")
        page.click("#listening_seconds")
        page.clock.fast_forward(1500)
        page.click("#jump")
        page.click("#replay")
        page.click("#pause")
        page.clock.fast_forward(8000)
        page.click("#pause")
        page.click("#typing_seconds")
        page.clock.fast_forward(2300)
        page.click("#finish")
        values = dict(row.split("=") for row in page.input_value("#results").splitlines())
        assert float(values["elapsed_seconds"]) == 3.8 and float(values["pause_seconds"]) == 8
        assert values["clip_starts"] == values["replays"] == "1"
        assert float(values["typing_seconds"]) == 2.3
        page.reload()
        page.set_content(Path("study/timer.html").read_text(encoding="utf8"))
        page.check("#consent")
        page.click("#start")
        page.clock.fast_forward(361000)
        assert "timeout=1" in page.input_value(
            "#results"
        ) and "elapsed_seconds=360.000" in page.input_value("#results")
        assert page.is_disabled("#finish")
        browser.close()
        print("Observer timer dry run and six-minute cap passed.")


if __name__ == "__main__":
    main()
