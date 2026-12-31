"""Optional smoke test. Run with Playwright installed and Chromium available."""

import json
import os
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = Path(__file__).resolve().parents[1]
URL = sys.argv[1] if len(sys.argv) > 1 else (BASE / "docs/index.html").as_uri()


def check(page):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(URL)
    expect(page.locator("#total")).to_have_text("10")
    expect(page.locator("#collision")).to_have_text("3")
    page.locator("#rows article").nth(3).click()
    expect(page.locator("article[aria-expanded=true] p")).to_contain_text("U+0301")
    page.select_option("#target", "macos")
    expect(page.locator("#other")).to_have_text("0")
    page.click("#clear")
    page.fill("#paths", "README.md\nReadme.md\nx/CON.txt")
    expect(page.locator("#total")).to_have_text("3")
    page.select_option("#target", "windows")
    expect(page.locator("#other")).to_have_text("1")
    page.select_option("#filter", "device")
    expect(page.locator("#rows article")).to_have_count(1)
    with page.expect_download() as download:
        page.click("#download")
    assert len(json.loads(download.value.path().read_bytes())) == 2
    page.click("#demo")
    page.click("#lang")
    expect(page.locator("h1")).to_contain_text("克隆")
    page.click("#guide")
    expect(page.locator("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    page.click("#lang")
    page.click("#git")
    page.fill("#repo", "not-a-repo")
    page.click("#fetch")
    expect(page.locator("#rows")).to_contain_text("owner/repo")
    page.route(
        "https://api.github.com/**",
        lambda route: route.fulfill(
            json={"tree": [{"path": "NUL.py", "type": "blob"}], "sha": "abcd1234"},
            headers={"Access-Control-Allow-Origin": "*"},
        ),
    )
    page.fill("#repo", "org/project")
    page.click("#fetch")
    expect(page.locator("#origin")).to_contain_text("abcd123")
    expect(page.locator("#rows")).to_contain_text("device")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "demo.txt").touch()
        page.locator("#files").set_input_files(tmp)
        expect(page.locator("#paths")).to_have_value("demo.txt")
    page.click("#demo")
    for width in [320, 390, 760, 820, 1200]:
        page.set_viewport_size({"width": width, "height": 820})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PW_EXE"))
        check(browser.new_page())
        browser.close()
        print("PathReef browser checks passed")
