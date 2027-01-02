"""Optional smoke test. Run with Playwright installed and Chromium available."""

import json
import os
import sys
import tempfile
import warnings
import zipfile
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
    page.locator("#rows .finding").nth(3).press("Enter")
    expect(page.locator(".finding[aria-expanded=true] p")).to_contain_text("U+0301")
    page.select_option("#target", "macos")
    expect(page.locator("#other")).to_have_text("0")
    page.click("#clear")
    page.fill("#paths", "README.md\nReadme.md\nx/CON.txt")
    expect(page.locator("#total")).to_have_text("3")
    page.select_option("#target", "windows")
    expect(page.locator("#other")).to_have_text("1")
    page.select_option("#filter", "device")
    expect(page.locator("#rows .finding")).to_have_count(1)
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
    page.click("#capture")
    expect(page.locator("#comparison")).to_contain_text("Baseline")
    expect(page.locator("#rows")).to_contain_text("No new issues")
    page.fill("#paths", "NUL.py\n\nData/Readme\ndata/README")
    expect(page.locator("#summary")).to_have_text("New findings · 2")
    expect(page.locator("#other")).to_have_text("0")
    page.locator(".finding").last.press("Enter")
    links = page.locator(".source-lines:visible button")
    expect(links).to_have_text(["Line 4", "Line 3"])
    for index, expected in enumerate(["data/README", "Data/Readme"]):
        links.nth(index).press("Enter")
        expect(page.locator("#paths")).to_be_focused()
        assert (
            page.locator("#paths").evaluate("e => e.value.slice(e.selectionStart, e.selectionEnd)")
            == expected
        )
    with page.expect_download() as download:
        page.click("#download")
    assert [item["kind"] for item in json.loads(download.value.path().read_bytes())] == [
        "collision",
        "collision",
    ]
    page.click("#lang")
    expect(page.locator("#summary")).to_have_text("新增问题 · 2")
    page.set_viewport_size({"width": 320, "height": 800})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator(".github")).to_be_in_viewport()
    page.set_viewport_size({"width": 1280, "height": 820})
    page.select_option("#target", "macos")
    expect(page.locator("#baseNote")).not_to_contain_text("已隐藏")
    page.select_option("#target", "windows")
    expect(page.locator("#baseNote")).to_contain_text("已隐藏 1 项")
    page.click("#resetBase")
    expect(page.locator("#other")).to_have_text("1")
    page.click("#lang")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "demo.txt").touch()
        page.locator("#files").set_input_files(tmp)
        expect(page.locator("#paths")).to_have_value("demo.txt")
        archive = Path(tmp) / "source.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.comment = b"example directory"
            for item in ["root/", "root/src/hello.py", "root/src/HELLO.py", "root/笔记/CON.txt"]:
                z.writestr(item, "content must never appear in the path viewer")
        page.locator("#archive").set_input_files(archive)
        expect(page.locator("#origin")).to_have_text("source.zip")
        expect(page.locator("#collision")).to_have_text("1")
        expect(page.locator("#other")).to_have_text("1")
        assert "content must" not in page.locator("#paths").input_value()
        with warnings.catch_warnings(), zipfile.ZipFile(archive, "w") as z:
            warnings.simplefilter("ignore", UserWarning)
            for item in ["root/", "root/a", "root/a/b", "root/d", "root/d"]:
                z.writestr(item, b"")
        page.locator("#archive").set_input_files(archive)
        expect(page.locator("#collision")).to_have_text("2")
        expect(page.locator("#other")).to_have_text("0")
        expect(page.locator("#rows")).to_contain_text("Duplicate ZIP file")
        page.locator(".finding").first.click()
        expect(page.locator(".source-lines:visible button")).to_have_text(["Line 4", "Line 5"])
        page.click("#capture")
        expect(page.locator("#rows")).to_contain_text("No new issues")
        page.select_option("#target", "macos")
        expect(page.locator("#rows")).to_contain_text("No new issues")
        page.click("#resetBase")
        page.click("#lang")
        expect(page.locator("#rows")).to_contain_text("文件和目录占用同一路径")
        page.select_option("#target", "macos")
        expect(page.locator("#collision")).to_have_text("2")
        page.click("#lang")
        page.click("#capture")
        page.click("#clear")
        expect(page.locator("#comparison")).to_be_hidden()
        page.fill("#paths", "normal\nnormal")
        expect(page.locator("#rows")).to_contain_text("No issues")
        archive.write_bytes(b"incomplete")
        page.locator("#archive").set_input_files(archive)
        expect(page.locator("#toast")).to_contain_text("unsupported ZIP")
    page.click("#demo")
    for width in [320, 390, 760, 820, 1200]:
        page.set_viewport_size({"width": width, "height": 820})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    assert not errors, errors


def check_guide(page):
    for filename in ("index.html", "zh.html"):
        page.goto((BASE / "docs/checkout-failed" / filename).as_uri())
        for target, count in (("portable", 5), ("windows", 4), ("macos", 2)):
            page.select_option("#os", target)
            assert page.locator("#total").inner_text().startswith(f"{count} ")
        page.locator("[data-version=fixed]").press("Enter")
        expect(page.locator(".issue")).to_have_count(0)
        expect(page.locator(".files li")).to_have_count(7)


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PW_EXE"))
        check(browser.new_page())
        if len(sys.argv) == 1:
            check_guide(browser.new_page())
        browser.close()
        print("PathReef browser checks passed")
