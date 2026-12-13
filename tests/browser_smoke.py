"""Run manually with Playwright against a disposable local server with both engines installed."""

import os
import shutil

from playwright.sync_api import sync_playwright


def main():
    port = int(os.environ.get("SYLLABRAID_TEST_PORT", "8765"))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1366, "height": 910})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
        page.click("#models")
        assert "Installed" in page.inner_text("#content")
        page.click("#closeDialog")
        page.click("#theme")
        page.click("#sample")
        page.click('[data-mode="offline"]')
        page.click("#advanced")
        page.select_option("#model", "base.en")
        page.select_option("#second", "parakeet")
        page.select_option("#language", "en")
        page.click("#start")
        page.wait_for_selector("#cues .cue", timeout=120000)
        assert "gospel" in page.inner_text("#cues").lower()
        page.click("#compare")
        page.locator(".at").first.click()
        page.wait_for_selector(".cue.playing .current")
        page.locator("[data-edit]").first.click()
        page.fill("#edit", "Testing <this> edit.")
        page.click("[data-save]")
        page.wait_for_selector("text=Edit saved")
        page.fill("#search", "nothing here")
        assert not page.locator(".cue:visible").count()
        page.fill("#search", "Testing")
        page.select_option("#format", "txt")
        with page.expect_download() as d:
            page.click("#export")
        assert "Testing <this> edit." in d.value.path().read_text()
        page.reload(wait_until="networkidle")
        page.locator(".job").first.click()
        page.wait_for_selector("text=Testing <this> edit.")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator("body").evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.click("#toggle")
        assert not errors, errors


if __name__ == "__main__":
    main()
