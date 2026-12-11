# -*- coding: utf-8 -*-
"""Start Elsevier/ASCE portal submissions WITHOUT computer-use / mouse steal.
Uses Playwright Chromium (isolated profile). Logs progress for agent follow-up.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

LOG = Path(
    r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\_pw_portal_start_log.json"
)
PROFILE = Path(r"C:\Users\asus\AppData\Local\Temp\pw-portal-isolated-profile")
STATE = Path(
    r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\_pw_elsevier_state.json"
)

TARGETS = [
    {
        "id": "apen",
        "name": "Applied Energy",
        "url": "https://www.editorialmanager.com/apen/",
        "ms": Path(
            r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\articles-products-dev\submission-archive\rereg-from-scratch\22-gas-apen\22-gas-apen-REALDATA-manuscript.docx"
        ),
    },
    {
        "id": "jhe",
        "name": "Journal of Hydrologic Engineering",
        "urls": [
            "https://www.editorialmanager.com/jrnhe/",
            "https://ascelibrary.org/journal/jhyeff",
            "https://www.editorialmanager.com/ascehy/",
        ],
        "ms": Path(
            r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\articles-products-dev\submission-archive\rereg-from-scratch\20-adwr-jhe\20-adwr-jhe-REALDATA-manuscript.docx"
        ),
    },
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
    LOG.write_text(json.dumps(arr[-100:], ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def probe(page, url: str, tid: str):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(2500)
        title = page.title()
        body = page.content().lower()
        signed_in = ("sign out" in body) or ("your submissions" in body) or ("author main menu" in body)
        login_form = ("login" in body) or ("sign in" in body) or ("username" in body)
        shot = LOG.parent / f"_pw_probe_{tid}.png"
        page.screenshot(path=str(shot), full_page=False)
        log(
            msg="probe",
            id=tid,
            url=page.url,
            title=title,
            signed_in=signed_in,
            login_form=login_form,
            shot=str(shot),
        )
        return {"url": page.url, "title": title, "signed_in": signed_in, "login_form": login_form}
    except Exception as e:
        log(msg="probe_fail", id=tid, url=url, err=str(e))
        return {"url": url, "error": str(e)}


def main():
    PROFILE.mkdir(parents=True, exist_ok=True)
    results = {}
    with sync_playwright() as p:
        launch_kwargs = dict(
            user_data_dir=str(PROFILE),
            headless=True,
            accept_downloads=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        # Prefer chrome channel if available; else chromium
        try:
            context = p.chromium.launch_persistent_context(channel="chrome", **launch_kwargs)
        except Exception:
            context = p.chromium.launch_persistent_context(**launch_kwargs)
        if STATE.exists():
            try:
                context.add_cookies(json.loads(STATE.read_text(encoding="utf-8")).get("cookies", []))
                log(msg="cookies_loaded", n=len(context.cookies()))
            except Exception as e:
                log(msg="cookies_skip", err=str(e))
        page = context.new_page()

        # Applied Energy
        apen = TARGETS[0]
        results["apen"] = probe(page, apen["url"], "apen")
        results["apen"]["ms_exists"] = apen["ms"].exists()

        # JHE — try candidate portals
        jhe = TARGETS[1]
        jhe_hits = []
        for u in jhe["urls"]:
            jhe_hits.append(probe(page, u, "jhe"))
        results["jhe"] = {"candidates": jhe_hits, "ms_exists": jhe["ms"].exists()}

        # Persist storage if any
        try:
            cookies = context.cookies()
            STATE.write_text(json.dumps({"cookies": cookies}, indent=2), encoding="utf-8")
            log(msg="state_saved", n=len(cookies))
        except Exception as e:
            log(msg="state_fail", err=str(e))

        context.close()

    out = LOG.parent / "_pw_portal_start_summary.json"
    summary = {
        "updated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "mode": "playwright_headless_no_computer_use",
        "asc_user_submits": True,
        "bsert_blocked_dual_submit": True,
        "results": results,
        "next": "If login required, continue with IDE browser session already authenticated by user OR use saved Elsevier cookies; then Start new submission for APEN then JHE.",
    }
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    log(msg="summary_written", path=str(out))
    print("DONE", out)


if __name__ == "__main__":
    main()
