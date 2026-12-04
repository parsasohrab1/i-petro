# -*- coding: utf-8 -*-
"""JoH upload using a copied Chrome profile (non-incognito cookies)."""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PACK = Path(r"C:\Users\asus\Documents\articles\hydrogate-joh-upload")
SUB_URL = (
    "https://submit.editorialmanager.com/HYDROL/"
    "1d2b9b3f-09b7-4cb0-9034-91421b5a6695/steps/submission-files-upload"
)
HOME = Path(r"https://submit.editorialmanager.com/HYDROL/submissions")
LOG = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\_pw_joh_upload2_log.json")
PROFILE_SRC = Path(r"C:\Users\asus\AppData\Local\Google\Chrome\User Data\Default")
PROFILE_DST = Path(r"C:\Users\asus\AppData\Local\Temp\pw-chrome-elsevier-profile")

FILES = [
    ("Manuscript", PACK / "HydroGate-JoH-REALDATA-manuscript.docx"),
    ("Abstract", PACK / "HydroGate-JoH-abstract.docx"),
    ("Cover letter", PACK / "HydroGate-JoH-cover-letter.docx"),
    ("Highlights", PACK / "HydroGate-JoH-highlights.docx"),
]


def log(**kw):
    arr = []
    if LOG.exists():
        try:
            arr = json.loads(LOG.read_text(encoding="utf-8"))
        except Exception:
            arr = []
    kw["ts"] = time.time()
    arr.append(kw)
    LOG.write_text(json.dumps(arr[-80:], indent=2), encoding="utf-8")
    print(kw, flush=True)


def prepare_profile():
    PROFILE_DST.mkdir(parents=True, exist_ok=True)
    # Copy essential cookie/login files only
    for name in ["Cookies", "Login Data", "Preferences", "Network Persistent State", "Secure Preferences"]:
        src = PROFILE_SRC / name
        if src.exists():
            try:
                shutil.copy2(src, PROFILE_DST / name)
            except Exception as e:
                log(msg="copy_skip", file=name, err=str(e))
    # Network folder cookies
    net = PROFILE_SRC / "Network"
    if net.exists():
        (PROFILE_DST / "Network").mkdir(exist_ok=True)
        for name in ["Cookies", "Cookies-journal"]:
            s = net / name
            if s.exists():
                try:
                    shutil.copy2(s, PROFILE_DST / "Network" / name)
                except Exception as e:
                    log(msg="copy_net_skip", file=name, err=str(e))


def upload_label(page, label: str, path: Path):
    page.locator("#trigger-input-required-items-dropdown").click(timeout=15000)
    page.get_by_role("option", name=label, exact=True).click()
    with page.expect_file_chooser(timeout=15000) as fc:
        # The Upload button next to required dropdown
        page.locator("button").filter(has_text="Upload").first.click()
    fc.value.set_files(str(path))
    page.wait_for_timeout(3000)
    log(msg="uploaded", label=label)


def main():
    prepare_profile()
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DST),
            channel="chrome",
            headless=False,
            accept_downloads=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.new_page()
        page.goto(SUB_URL, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(4000)
        log(msg="opened", url=page.url, title=page.title())

        if "sign in" in page.content().lower() and "your submissions" not in page.content().lower():
            # try submissions home
            page.goto("https://submit.editorialmanager.com/HYDROL/submissions", wait_until="domcontentloaded", timeout=120000)
            page.wait_for_timeout(3000)
            log(msg="submissions", url=page.url, title=page.title())

        if "submission-files-upload" not in page.url:
            # Start new or open incomplete
            if page.get_by_role("button", name="Start a new submission").count():
                page.get_by_role("button", name="Start a new submission").click()
                page.wait_for_timeout(3000)
                # Research paper
                if page.get_by_text("Research paper").count():
                    page.get_by_text("Research paper").first.click()
                    page.get_by_role("button", name="Save and continue").click()
                    page.wait_for_timeout(4000)
            log(msg="after_start", url=page.url)

        if "submission-files-upload" in page.url:
            try:
                cb = page.get_by_role("checkbox")
                if cb.count():
                    cb.first.check(force=True)
            except Exception:
                pass
            for label, path in FILES:
                try:
                    upload_label(page, label, path)
                except Exception as e:
                    log(msg="fail", label=label, err=str(e))
            try:
                page.get_by_role("button", name="Save and continue").click()
                page.wait_for_timeout(4000)
                log(msg="continued", url=page.url, title=page.title())
            except Exception as e:
                log(msg="continue_fail", err=str(e))
        else:
            log(msg="NOT_ON_UPLOAD", url=page.url)

        # reviewer yes sweep
        for _ in range(10):
            html = page.content().lower()
            if "willing" in html or "available to review" in html:
                for name in ["Yes", "YES", "I agree", "Willing"]:
                    if page.get_by_role("radio", name=name).count():
                        page.get_by_role("radio", name=name).first.check(force=True)
                        log(msg="reviewer_yes", name=name)
                        break
            if page.get_by_role("button", name="Save and continue").count():
                page.get_by_role("button", name="Save and continue").first.click()
                page.wait_for_timeout(2500)
                log(msg="step", url=page.url)
            elif page.get_by_role("button", name="Submit").count():
                # Do not auto-final-submit without files confirmed; log only
                log(msg="submit_button_visible", url=page.url)
                break
            else:
                break

        log(msg="final", url=page.url, title=page.title())
        page.wait_for_timeout(8000)
        context.close()


if __name__ == "__main__":
    main()
