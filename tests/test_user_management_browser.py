"""Optional browser regression test: only run against a disposable TEST_DATABASE_URL."""
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
import urllib.request
import pytest

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="disposable test database required")

def test_owner_creates_and_invites_through_browser(monkeypatch):
    playwright = pytest.importorskip("playwright.sync_api")
    import psycopg
    from server import db, security
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("OPEN_ACCESS", "0")
    monkeypatch.setenv("COOKIE_SECURE", "0")
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    db.close()
    db.init_schema()
    with psycopg.connect(URL) as conn:
        conn.execute("INSERT INTO users (id,email,name,pw_hash,role) VALUES (%s,%s,%s,%s,'owner') ON CONFLICT (id) DO NOTHING",
                     ("browser_owner","browser-owner@example.test","Browser Owner",security.hash_password("browser-test-123")))
    db.close()
    chrome = shutil.which("chrome") or shutil.which("chromium")
    if os.name=="nt" and not chrome:
        p = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        if p.exists(): chrome=str(p)
    if not chrome:
        pytest.skip("system Chrome required")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0)); port=sock.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","server.app:app","--host","127.0.0.1","--port",str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(80):
            try:
                with urllib.request.urlopen(base+"/healthz",timeout=1) as response:
                    if response.status==200: break
            except OSError: time.sleep(.25)
        else: pytest.fail("test server was not ready")
        with playwright.sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=chrome,headless=True)
            context=browser.new_context()
            page=context.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(base+"/login",wait_until="domcontentloaded")
            page.locator("#e").fill("browser-owner@example.test")
            page.locator("#p").fill("browser-test-123")
            page.locator("#b").click()
            page.wait_for_url(base+"/",timeout=30000)
            page.locator('#mods [data-act="mod"][data-k="bpms"]').click()
            if not page.locator('#subs [data-k="members"]').is_visible():
                page.locator('#subs [data-act="subs-more"]').click()
            page.locator('#subs [data-k="members"]').click()
            page.locator('[data-act="owner-add-user"]').click()
            page.locator("#f_name").fill("Browser Direct")
            page.locator("#f_email").fill("direct-browser@example.test")
            page.locator("#f_password").fill("browser-test-456")
            with page.expect_response(lambda r:r.url==base+"/api/users" and r.request.method=="POST") as request:
                page.locator('#drawer button[type="submit"]').click()
            assert request.value.status==200, request.value.text()
            page.locator("#ownerAccounts").get_by_text("direct-browser@example.test",exact=True).wait_for(timeout=10000)
            page.locator('[data-act="owner-invite-user"]').click()
            page.locator("#f_email").fill("invite-browser@example.test")
            with page.expect_response(lambda r:r.url==base+"/api/users/invite" and r.request.method=="POST") as request:
                page.locator('#drawer button[type="submit"]').click()
            assert request.value.status==200, request.value.text()
            page.locator("#inviteLink").wait_for(timeout=10000)
            link=page.locator("#inviteLink").input_value()
            page.locator("#ownerAccounts").get_by_text("invite-browser@example.test",exact=True).wait_for(timeout=10000)
            invited=browser.new_context().new_page()
            invited.goto(link,wait_until="domcontentloaded")
            invited.locator("#n").fill("Browser Invited")
            invited.locator("#p").fill("browser-test-789")
            invited.locator("#b").click()
            invited.wait_for_url(base+"/login")
            invited.locator("#e").fill("invite-browser@example.test")
            invited.locator("#p").fill("browser-test-789")
            invited.locator("#b").click()
            invited.wait_for_url(base+"/")
            assert invited.request.get(base+"/api/me").json()["role"]=="member"
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=15)
