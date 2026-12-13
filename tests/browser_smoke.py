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
        if os.getenv("SYLLABRAID_SHOTS"):
            page.screenshot(path="docs/home.png", full_page=True)
        page.click("#models")
        assert "Installed" in page.inner_text("#content")
        page.click("#closeDialog")
        page.click("#theme")
        page.click("#sample")
        page.click('[data-mode="offline"]')
        page.click("#advanced")
        page.fill("#threads", "1")
        page.select_option("#model", "base.en")
        page.select_option("#second", "parakeet")
        page.select_option("#language", "en")
        page.click("#start")
        page.wait_for_selector("#cues .cue", timeout=240000)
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
        page.locator("#cues").get_by_text("Testing <this> edit.").first.wait_for()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator("body").evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.click("#toggle")
        page.click("#new")
        page.set_viewport_size({"width": 1366, "height": 930})
        page.click("#theme")
        page.click("#sample")
        page.select_option("#model", "base.en")
        page.click('[data-mode="adaptive"]')
        assert page.input_value("#model") == "tiny"
        assert page.input_value("#second") == "parakeet"
        page.click('[data-mode="accurate"]')
        assert page.input_value("#model") == "base.en"
        page.click('[data-mode="adaptive"]')
        page.select_option("#effort", "1")
        if not page.locator("#advancedPanel").is_visible():
            page.click("#advanced")
        page.fill("#threads", "1")
        page.set_input_files(
            "#dictionary", {"name": "course.txt", "mimeType": "text/plain", "buffer": b"gospel\n"}
        )
        page.wait_for_selector("#dictionary")
        assert page.input_value("#glossary").strip() == "gospel"
        page.click("#start")
        page.wait_for_selector("#cues .cue", timeout=240000)
        assert "gospel" in page.inner_text("#cues").lower()
        assert "estimated error" in page.locator("#w0").get_attribute("title")
        assert "1 match" in page.inner_text("#matches")
        page.click(".routing summary")
        assert "parakeet" in page.inner_text(".routing")
        if os.getenv("SYLLABRAID_SHOTS"):
            page.screenshot(path="docs/adaptive.png", full_page=True)
        page.click("#nextCue")
        page.wait_for_selector("#activeQueue:visible")
        page.click("#stepCue")
        page.locator("#w0").focus()
        page.keyboard.press("ArrowRight")
        assert page.locator("#w1").evaluate("(e)=>e===document.activeElement")
        page.keyboard.press("Enter")
        page.wait_for_selector("#activeQueue", state="hidden")
        page.locator("[data-edit]").first.click()
        page.fill("#edit", "Temporary text")
        page.keyboard.press("Escape")
        assert "Temporary text" not in page.inner_text("#cues")
        page.locator("[data-edit]").first.click()
        page.fill("#edit", "Revised by hand")
        page.keyboard.press("Control+Enter")
        page.locator("#cues").get_by_text("Revised by hand").first.wait_for()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator("body").evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.set_viewport_size({"width": 1366, "height": 930})
        page.click("#new")
        page.click("#sample")
        page.click('[data-mode="fast"]')
        page.select_option("#model", "tiny")
        page.select_option("#language", "en")
        if not page.locator("#advancedPanel").is_visible():
            page.click("#advanced")
        page.select_option("#device", "cpu")
        page.click("#start")
        page.wait_for_selector("#cues .cue", timeout=120000)
        assert "Single model" in page.inner_text(".routing")
        assert "estimated error" in page.locator("#w0").get_attribute("title")
        assert not errors, errors
        print("Passed offline, adaptive and fast GUI checks")


if __name__ == "__main__":
    main()
