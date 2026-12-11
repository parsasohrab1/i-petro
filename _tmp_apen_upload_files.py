# -*- coding: utf-8 -*-
"""Upload APEN draft files via Playwright (no computer-use). Uses Chrome channel."""
from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

DRAFT = (
    "https://submit.editorialmanager.com/APEN/"
    "0694683f-4216-4674-b027-a1d013dd8fc8/steps/submission-files-upload"
)
PACK = Path(r"C:\Users\asus\Documents\articles\gas-apen-upload")
LOG = Path(
    r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\_pw_apen_upload_log.json"
)
PROFILE = Path(r"C:\Users\asus\AppData\Local\Temp\pw-apen-upload-profile")

FILES = [
    ("Manuscript [with title page]", PACK / "22-gas-apen-REALDATA-manuscript.docx"),
    ("Cover letter", PACK / "22-gas-apen-cover-letter.docx"),
    ("Highlights", PACK / "22-gas-apen-highlights.docx"),
]


def log(**kw):
    arr = []
    if LOG.exists():
        try:
            arr = json.loads(LOG.read_text(encoding="utf-8"))
        except Exception:
            arr = []
    kw["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    arr.append(kw)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(arr[-80:], ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def select_type(page, label: str):
    combo = page.get_by_role("combobox", name="Choose file type to upload").first
    combo.click()
    page.get_by_role("option", name=label, exact=True).click()
    page.wait_for_timeout(500)


def upload_one(page, label: str, path: Path):
    select_type(page, label)
    with page.expect_file_chooser(timeout=20000) as fc:
        page.get_by_role("button", name="Upload").first.click()
    fc.value.set_files(str(path))
    page.wait_for_timeout(4000)
    log(msg="uploaded", label=label, file=path.name)


def main():
    PROFILE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        # Try chrome channel first
        try:
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE),
                channel="chrome",
                headless=True,
                accept_downloads=True,
                args=["--disable-blink-features=AutomationControlled"],
            )
        except Exception as e:
            log(msg="chrome_fail", err=str(e))
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE),
                headless=True,
                accept_downloads=True,
            )
        page = context.new_page()
        page.goto(DRAFT, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(4000)
        log(msg="opened", url=page.url, title=page.title())

        body = page.content().lower()
        if "sign in" in body and "upload your submission" not in body:
            # try submissions then draft
            page.goto(
                "https://submit.editorialmanager.com/APEN/submissions",
                wait_until="domcontentloaded",
                timeout=120000,
            )
            page.wait_for_timeout(3000)
            log(msg="needs_login", url=page.url, title=page.title())
            shot = LOG.parent / "_pw_apen_needs_login.png"
            page.screenshot(path=str(shot))
            context.close()
            return

        # COI checkbox
        try:
            page.locator("#doiCheckbox").check(force=True)
            log(msg="coi_checked")
        except Exception as e:
            log(msg="coi_skip", err=str(e))

        for label, path in FILES:
            try:
                upload_one(page, label, path)
            except Exception as e:
                log(msg="upload_fail", label=label, err=str(e))
                shot = LOG.parent / f"_pw_apen_fail_{label[:12].replace(' ','_')}.png"
                page.screenshot(path=str(shot))

        shot = LOG.parent / "_pw_apen_after_upload.png"
        page.screenshot(path=str(shot), full_page=True)
        log(msg="after_upload", url=page.url, shot=str(shot))

        # Try continue if enabled
        btn = page.get_by_role("button", name="Save and continue")
        try:
            if btn.is_enabled():
                btn.click()
                page.wait_for_timeout(4000)
                log(msg="continued", url=page.url, title=page.title())
            else:
                log(msg="continue_disabled")
        except Exception as e:
            log(msg="continue_fail", err=str(e))

        context.close()


if __name__ == "__main__":
    main()
