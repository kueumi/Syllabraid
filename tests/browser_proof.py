"""Playwright review loop. Use only against a disposable Syllabraid home."""

import os
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def main():
    port = int(os.getenv("SYLLABRAID_TEST_PORT", "8767"))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1376, "height": 940})
        errors = []

        outside = []
        page.on(
            "request",
            lambda r: (
                outside.append(1) if urlsplit(r.url).hostname not in (None, "127.0.0.1") else None
            ),
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(13000)
        page.goto(f"http://127.0.0.1:{port}", wait_until="networkidle")
        if os.getenv("SYLLABRAID_SHOTS"):
            page.screenshot(path="docs/start.png")
        page.select_option("#model", "base.en")
        page.select_option("#language", "zh")
        assert page.input_value("#model") in {"base", "tiny", "turbo"}
        assert page.input_value("#language") == "zh"
        assert page.locator("#model option[value=parakeet]").evaluate("(el) => el.disabled")
        page.click('[data-mode="adaptive"]')
        assert page.input_value("#language") == "zh"
        page.select_option("#language", "")
        page.click("#proofImport")
        page.set_input_files(
            "#pairText",
            {"name": "notes.txt", "mimeType": "text/plain", "buffer": b"Example example [inaudible]"},
        )
        page.click("#pair button[type=submit]")
        page.wait_for_selector("#listItems:has-text('Adjacent repetition')")
        with page.expect_download() as check:
            page.click("#listDownload")
        assert "untimed" in check.value.path().read_text()
        page.click("#listClose")
        page.click("#proofImport")
        page.set_input_files(
            "#pairText",
            {
                "name": "sample.vtt",
                "mimeType": "text/vtt",
                "buffer": b"WEBVTT\n\n00:00.100 --> 00:02.000\nSample text",
            },
        )
        page.check("#pairExact")
        page.click("#pair button[type=submit]")
        page.wait_for_selector("#listItems:has-text('Sample text')")
        page.click("#listClose")
        page.click("#proofDemo")
        page.wait_for_selector("#pEdit")
        page.wait_for_selector("#pPlay:has-text('Pause')")
        page.wait_for_selector("#pPlay:has-text('Replay')")
        assert page.locator("#pAudio").evaluate("(a)=>a.paused && a.currentTime>0")
        assert page.locator("#pRows button").count() > 1
        if os.getenv("SYLLABRAID_SHOTS"):
            page.screenshot(path="docs/proof.png")
        page.uncheck("#pAuto")
        page.select_option("#pMethod", "exact")
        page.wait_for_selector("#pMethodInfo")
        page.click("#pApply")
        page.wait_for_selector("#proof:not([aria-busy]) #pEdit")
        assert page.input_value("#pMethod") == "exact"
        assert "Exact schedule" in page.inner_text("#pCaveat")
        page.fill("#pBudget", "15")
        page.fill("#pSwitch", "1")
        page.click("#pApply")
        page.wait_for_selector("text=0s of 15s used", state="visible")
        page.wait_for_selector("#pCaveat:has-text('Starts count')")
        page.locator("#pPhrase").focus()
        page.keyboard.press("ArrowRight")
        assert "Passage 2" in page.inner_text(".pOver")
        page.keyboard.press("ArrowLeft")
        page.keyboard.press("e")
        assert page.locator("#pEdit").evaluate("(el)=>el===document.activeElement")
        page.fill(
            "#pEdit",
            "An edited <b>literal</b> transcript. Español Français Köln 中文 日本語 한글 العربية",
        )
        page.check("#pCorrected")
        page.keyboard.press("Control+Enter")
        page.wait_for_selector("text=1 done")
        page.click("#pSkip")
        page.wait_for_selector("text=1 skipped")
        page.click("#pClose")
        page.wait_for_selector(
            "text=An edited <b>literal</b> transcript. Español Français Köln 中文 日本語 한글 العربية"
        )
        with page.expect_download() as d:
            page.click("#export")
        assert "Español Français Köln 中文 日本語 한글 العربية" in d.value.path().read_text(
            encoding="utf-8"
        )
        page.reload(wait_until="networkidle")
        page.locator(".job").first.click()
        page.click("#theme")
        page.click("#proofStart")
        page.wait_for_selector("text=1 skipped")
        assert page.input_value("#pMethod") == "exact"
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator("#proof").evaluate("(el)=>el.scrollWidth<=el.clientWidth+1")
        if os.getenv("SYLLABRAID_SHOTS"):
            page.screenshot(path="docs/proof-mobile.png")
        page.click("#pClose")
        page.click("#toggle")
        page.click("#new")
        page.click("#proofImport")
        page.set_input_files(
            "#pair input[name=file]", str(Path("syllabraid/web/sample.flac").resolve())
        )
        page.set_input_files(
            "#pair input[name=transcript]",
            {
                "name": "test.srt",
                "mimeType": "text/plain",
                "buffer": b"1\n00:00:00,200 --> 00:00:02,000\nExternal captions",
            },
        )
        page.click("#pair button[type=submit]")
        page.wait_for_selector("#pCaveat:has-text('Approximate')")
        page.fill("#pBudget", "4")
        page.click("#pApply")
        page.wait_for_selector("#pEdit")
        assert page.input_value("#pEdit") == "External captions"
        page.click("#pSave")
        page.wait_for_selector("#pBack")
        page.click("#pBack")
        page.click("#toggle")
        page.click("#new")
        page.click("#proofImport")
        page.set_input_files(
            "#pair input[name=file]", str(Path("syllabraid/web/sample.flac").resolve())
        )
        page.set_input_files(
            "#pair input[name=transcript]",
            {"name": "plain.csv", "mimeType": "text/plain", "buffer": b"start,end,word\n1,2,Ordinary"},
        )
        page.uncheck("#pairReview")
        page.click("#pair button[type=submit]")
        page.wait_for_selector("#cues:has-text('Ordinary')")
        assert not page.locator("#proof").is_visible()
        assert not errors, errors
        assert not outside
        browser.close()
        print("Demo, playback, revision, edits, export, resume, phone and SRT import passed.")


if __name__ == "__main__":
    main()
