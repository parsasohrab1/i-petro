# -*- coding: utf-8 -*-
"""Complete JoH HydroGate file uploads via Playwright (native file picker)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PACK = Path(r"C:\Users\asus\Documents\articles\hydrogate-joh-upload")
SUB_URL = (
    "https://submit.editorialmanager.com/HYDROL/"
    "1d2b9b3f-09b7-4cb0-9034-91421b5a6695/steps/submission-files-upload"
)
STATE = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\_pw_elsevier_state.json")
OUT = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\_pw_joh_upload_log.json")

FILES = {
    "Manuscript": PACK / "HydroGate-JoH-REALDATA-manuscript.docx",
    "Abstract": PACK / "HydroGate-JoH-abstract.docx",
    "Cover letter": PACK / "HydroGate-JoH-cover-letter.docx",
    "Highlights": PACK / "HydroGate-JoH-highlights.docx",
}


def log(msg: str, **kw):
    print(msg, flush=True)
    data = {"msg": msg, **kw, "ts": time.time()}
    prev = []
    if OUT.exists():
        try:
            prev = json.loads(OUT.read_text(encoding="utf-8"))
            if not isinstance(prev, list):
                prev = [prev]
        except Exception:
            prev = []
    prev.append(data)
    OUT.write_text(json.dumps(prev[-50:], indent=2), encoding="utf-8")


def upload_one(page, label: str, path: Path):
    assert path.exists(), path
    # open required file-type dropdown
    trigger = page.locator("#trigger-input-required-items-dropdown")
    trigger.click()
    page.get_by_role("option", name=label, exact=True).click()
    # file input appears / is associated with Upload
    with page.expect_file_chooser() as fc_info:
        page.get_by_role("button", name="Upload").first.click()
    chooser = fc_info.value
    chooser.set_files(str(path))
    page.wait_for_timeout(2500)
    log("uploaded", label=label, file=path.name)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "upload"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, channel="chrome")
        context = browser.new_context(storage_state=str(STATE) if STATE.exists() else None)
        page = context.new_page()
        page.goto(SUB_URL, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(3000)
        title = page.title()
        url = page.url
        log("opened", title=title, url=url)

        if "sign in" in title.lower() or "welcome" in title.lower() or "login" in url.lower():
            log("NEED_LOGIN", url=url)
            # leave browser open for OTL handshake
            print("NEED_LOGIN")
            print(url)
            # keep alive for external OTL navigation instruction file
            flag = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\_pw_otl_url.txt")
            for _ in range(180):  # up to ~15 min
                if flag.exists():
                    otl = flag.read_text(encoding="utf-8").strip()
                    if otl.startswith("http"):
                        page.goto(otl, wait_until="domcontentloaded", timeout=120000)
                        page.wait_for_timeout(4000)
                        context.storage_state(path=str(STATE))
                        log("logged_in_via_otl")
                        flag.unlink(missing_ok=True)
                        page.goto(SUB_URL, wait_until="domcontentloaded", timeout=120000)
                        break
                time.sleep(5)
            else:
                log("login_timeout")
                browser.close()
                return 2

        # ensure on upload step
        if "submission-files-upload" not in page.url:
            page.goto(SUB_URL, wait_until="domcontentloaded", timeout=120000)
            page.wait_for_timeout(2000)

        # Word format already default usually
        if page.get_by_text("Microsoft Word or similar").count():
            try:
                page.get_by_text("Microsoft Word or similar").click(timeout=2000)
            except Exception:
                pass

        # Competing interests checkbox if needed
        try:
            cb = page.get_by_role("checkbox").first
            if cb.count() and not cb.is_checked():
                cb.check(force=True)
                log("checked_competing_interests")
        except Exception as e:
            log("checkbox_skip", err=str(e))

        for label, path in FILES.items():
            try:
                upload_one(page, label, path)
            except Exception as e:
                log("upload_fail", label=label, err=str(e))
                # retry once
                page.wait_for_timeout(1000)
                try:
                    upload_one(page, label, path)
                except Exception as e2:
                    log("upload_fail2", label=label, err=str(e2))

        context.storage_state(path=str(STATE))
        # Save and continue
        try:
            page.get_by_role("button", name="Save and continue").click()
            page.wait_for_timeout(4000)
            log("save_continue", url=page.url, title=page.title())
        except Exception as e:
            log("save_continue_fail", err=str(e))

        # Answer reviewer willingness YES wherever visible
        for _ in range(8):
            body = page.content().lower()
            if "review" in body and ("willing" in body or "available to review" in body or "reviewer" in body):
                for name in ["Yes", "YES", "I am willing", "Willing"]:
                    loc = page.get_by_role("radio", name=name)
                    if loc.count():
                        loc.first.check(force=True)
                        log("reviewer_yes", name=name)
                        break
                    btn = page.get_by_role("button", name=name)
                    if btn.count():
                        btn.first.click()
                        log("reviewer_yes_btn", name=name)
                        break
            # try continue
            cont = page.get_by_role("button", name="Save and continue")
            if cont.count():
                cont.first.click()
                page.wait_for_timeout(2500)
                log("step", url=page.url)
            else:
                break

        context.storage_state(path=str(STATE))
        log("done", url=page.url, title=page.title())
        print("FINAL", page.url)
        print("TITLE", page.title())
        # keep open briefly
        page.wait_for_timeout(5000)
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
