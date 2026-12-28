"""Server tests need PostgreSQL: set TEST_DATABASE_URL (CI does), otherwise they are skipped."""
import json
import os

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("psycopg_pool")
URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL not set")

H = {"X-Requested-With": "ppt"}


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    os.environ["DATABASE_URL"] = URL
    os.environ["COOKIE_SECURE"] = "0"
    from server import db, manage
    db.close()
    db.init_schema()
    with db.pool().connection() as c:
        c.execute("TRUNCATE users, sessions, docs, assets, audit, agent_tokens, user_invitations CASCADE")
    for uid, role in (("boss", "owner"), ("adm", "admin"), ("ann", "member"), ("bob", "member")):
        from server import security
        with db.pool().connection() as c:
            c.execute("INSERT INTO users (id, email, name, pw_hash, role) VALUES (%s,%s,%s,%s,%s)",
                      (uid, f"{uid}@x.io", uid, security.hash_password("correct-horse-1"), role))
    from fastapi.testclient import TestClient
    from server.app import app
    with TestClient(app) as c:
        yield c
    db.close()


def client_as(env, uid):
    from fastapi.testclient import TestClient
    from server.app import app
    c = TestClient(app)
    r = c.post("/api/login", json={"email": f"{uid}@x.io", "password": "correct-horse-1"}, headers=H)
    assert r.status_code == 200, r.text
    c.__enter__()
    return c


def test_login_required_and_wrong_password(env):
    from fastapi.testclient import TestClient
    from server.app import app
    anon = TestClient(app)
    assert anon.get("/api/me").status_code == 401
    assert anon.get("/api/col", params={"path": "tasks"}).status_code == 401
    assert anon.post("/api/login", json={"email": "ann@x.io", "password": "nope"}, headers=H).status_code == 401
    assert anon.get("/", follow_redirects=False).status_code == 302


def test_csrf_header_required_for_writes(env):
    ann = client_as(env, "ann")
    assert ann.put("/api/doc", params={"path": "reports/ann/items/2026-10-01"}, json={"text": "x"}).status_code == 403
    assert ann.put("/api/doc", params={"path": "reports/ann/items/2026-10-01"}, json={"text": "x"}, headers=H).status_code == 200


def test_me_roles(env):
    assert client_as(env, "boss").get("/api/me").json()["isOwner"] is True
    adm = client_as(env, "adm").get("/api/me").json()
    assert adm["canEdit"] and not adm["isOwner"]
    assert not client_as(env, "ann").get("/api/me").json()["canEdit"]


def test_reports_and_mindtest_are_private_to_person_and_owner(env):
    ann, bob, boss, adm = (client_as(env, u) for u in ("ann", "bob", "boss", "adm"))
    for p in ("reports/ann/items/d1", "mindtest/ann/items/result", "iqtest/ann/items/result"):
        assert ann.put("/api/doc", params={"path": p}, json={"v": 1}, headers=H).status_code == 200
        assert ann.get("/api/doc", params={"path": p}).json()["exists"]
        assert boss.get("/api/doc", params={"path": p}).json()["exists"]
        assert bob.get("/api/doc", params={"path": p}).status_code == 403
        assert adm.get("/api/doc", params={"path": p}).status_code == 403           # admins are not the owner
        assert bob.put("/api/doc", params={"path": p}, json={"v": 2}, headers=H).status_code == 403
        assert boss.put("/api/doc", params={"path": p}, json={"v": 2}, headers=H).status_code == 403


def test_tasks_are_filtered_per_member(env):
    adm, ann, bob = (client_as(env, u) for u in ("adm", "ann", "bob"))
    adm.put("/api/doc", params={"path": "tasks/t1"}, json={"assignee": "ann", "created_by": "adm"}, headers=H)
    adm.put("/api/doc", params={"path": "tasks/t2"}, json={"assignee": "bob", "created_by": "adm"}, headers=H)
    ids = lambda c: [d["id"] for d in c.get("/api/col", params={"path": "tasks"}).json()["docs"]]
    assert ids(ann) == ["t1"] and ids(bob) == ["t2"] and set(ids(adm)) == {"t1", "t2"}
    assert ann.get("/api/doc", params={"path": "tasks/t2"}).status_code == 403
    assert ann.put("/api/doc", params={"path": "tasks/t2"}, json={"assignee": "bob"}, headers=H).status_code == 403


def test_members_finance_scholarship_rules(env):
    boss, adm, ann = (client_as(env, u) for u in ("boss", "adm", "ann"))
    adm.put("/api/doc", params={"path": "members/bob"}, json={"full_name": "Bob"}, headers=H)
    assert ann.get("/api/doc", params={"path": "members/bob"}).status_code == 403
    assert ann.get("/api/col", params={"path": "members"}).json()["docs"] == []
    assert ann.put("/api/doc", params={"path": "members/ann"}, json={"full_name": "Ann"}, headers=H).status_code == 200
    assert adm.put("/api/doc", params={"path": "finance/f1"}, json={"a": 1}, headers=H).status_code == 200
    assert ann.get("/api/doc", params={"path": "finance/f1"}).status_code == 403
    assert boss.put("/api/doc", params={"path": "settings/scholar"}, json={"x": 1}, headers=H).status_code == 200
    assert adm.get("/api/doc", params={"path": "settings/scholar"}).status_code == 403
    assert ann.put("/api/doc", params={"path": "settings/company"}, json={"x": 1}, headers=H).status_code == 403
    assert adm.put("/api/doc", params={"path": "settings/company"}, json={"x": 1}, headers=H).status_code == 200


def test_attendance_admin_can_close_exit(env):
    ann, adm, bob = (client_as(env, u) for u in ("ann", "adm", "bob"))
    assert ann.put("/api/doc", params={"path": "attendance/ann/days/2026-10-30"}, json={"in": "09:00"}, headers=H).status_code == 200
    assert adm.put("/api/doc", params={"path": "attendance/ann/days/2026-10-30"}, json={"in": "09:00", "out": "17:00"}, headers=H).status_code == 200
    assert bob.get("/api/doc", params={"path": "attendance/ann/days/2026-10-30"}).status_code == 403


def test_path_validation_and_doc_vs_collection(env):
    ann = client_as(env, "ann")
    assert ann.get("/api/doc", params={"path": "tasks"}).status_code == 400            # a collection is not a document
    assert ann.get("/api/col", params={"path": "tasks/t1"}).status_code == 400
    assert ann.get("/api/doc", params={"path": "tasks/../members/x"}).status_code == 400
    assert ann.put("/api/doc", params={"path": "market/data/x"}, content="[1]", headers=H).status_code in (400, 422)


def test_delete_and_overwrite(env):
    adm = client_as(env, "adm")
    adm.put("/api/doc", params={"path": "products/p1"}, json={"n": 1}, headers=H)
    adm.put("/api/doc", params={"path": "products/p1"}, json={"n": 2}, headers=H)
    assert adm.get("/api/doc", params={"path": "products/p1"}).json()["data"] == {"n": 2}
    assert adm.delete("/api/doc", params={"path": "products/p1"}, headers=H).status_code == 200
    assert adm.get("/api/doc", params={"path": "products/p1"}).json() == {"exists": False}


def test_assets_roundtrip_and_unsafe_type_downgraded(env):
    ann = client_as(env, "ann")
    r = ann.post("/api/assets", files={"file": ("sig.png", b"\x89PNG-bytes", "image/png")}, headers=H)
    aid = r.json()["id"]
    got = ann.get(f"/_blob/{aid}")
    assert got.content == b"\x89PNG-bytes" and got.headers["content-type"] == "image/png"
    r = ann.post("/api/assets", files={"file": ("x.html", b"<script>alert(1)</script>", "text/html")}, headers=H)
    got = ann.get(f"/_blob/{r.json()['id']}")
    assert got.headers["content-type"] == "application/octet-stream"
    from fastapi.testclient import TestClient
    from server.app import app
    assert TestClient(app).get(f"/_blob/{aid}").status_code == 401


def test_asset_delete_only_by_uploader_or_owner(env):
    ann = client_as(env, "ann")
    aid = ann.post("/api/assets", files={"file": ("sig.png", b"\x89PNG", "image/png")}, headers=H).json()["id"]
    assert client_as(env, "bob").delete(f"/api/assets/{aid}", headers=H).status_code == 403
    assert ann.delete(f"/api/assets/{aid}", headers=H).status_code == 200
    assert ann.get(f"/_blob/{aid}").status_code == 404


def test_removed_member_loses_access_until_reactivated(env):
    from fastapi.testclient import TestClient
    from server import db, manage, security
    from server.app import app
    with db.pool().connection() as c:
        c.execute("INSERT INTO users (id, email, name, pw_hash, role) VALUES (%s,%s,%s,%s,%s)",
                  ("gone", "gone@x.io", "gone", security.hash_password("correct-horse-1"), "member"))
    gone, boss, adm = (client_as(env, u) for u in ("gone", "boss", "adm"))
    p = {"path": "members/gone"}
    assert gone.put("/api/doc", params=p, json={"full_name": "G"}, headers=H).status_code == 200
    assert adm.delete("/api/doc", params=p, headers=H).status_code == 200          # only the owner's removal closes the login
    assert gone.get("/api/me").status_code == 200
    assert gone.put("/api/doc", params=p, json={"full_name": "G"}, headers=H).status_code == 200
    assert boss.delete("/api/doc", params=p, headers=H).status_code == 200
    assert gone.get("/api/me").status_code == 401
    login = {"email": "gone@x.io", "password": "correct-horse-1"}
    assert TestClient(app).post("/api/login", json=login, headers=H).status_code == 401
    manage.activate_user(type("A", (), {"email": "gone@x.io"}))
    assert TestClient(app).post("/api/login", json=login, headers=H).status_code == 200


def test_index_is_served_with_shim_after_login(env):
    r = client_as(env, "ann").get("/")
    assert r.status_code == 200 and r.text.startswith('<script src="/shim.js"></script>')
    assert "window.claude" in client_as(env, "ann").get("/shim.js").text


def test_import_backup_maps_collections(env, tmp_path):
    from server import manage
    f = tmp_path / "b.json"
    f.write_text(json.dumps({"collections": {
        "members": [{"id": "carl", "full_name": "Carl"}],
        "reports": [{"member": "carl", "id": "2026-10-01", "text": "t"}],
        "tenders": [{"id": "T1", "title": "x"}],
        "settings": [{"name_fa": "ش"}]}}), encoding="utf-8")
    manage.main(["import-backup", str(f)])
    boss = client_as(env, "boss")
    assert boss.get("/api/doc", params={"path": "members/carl"}).json()["data"] == {"full_name": "Carl"}
    assert boss.get("/api/doc", params={"path": "reports/carl/items/2026-10-01"}).json()["data"] == {"text": "t"}
    assert boss.get("/api/doc", params={"path": "market/data/tenders/T1"}).json()["exists"]
    assert boss.get("/api/doc", params={"path": "settings/company"}).json()["data"] == {"name_fa": "ش"}


def test_security_headers(env):
    boss = client_as(env, "boss")
    assert "frame-ancestors 'self'" in boss.get("/").headers["content-security-policy"]
    assert boss.get("/api/me").headers["cache-control"] == "no-store"
    assert boss.get("/healthz").headers["x-content-type-options"] == "nosniff"


def test_agent_token_scope_audit_and_revoke(env, capsys):
    from fastapi.testclient import TestClient
    from server import manage
    from server.app import app
    adm = client_as(env, "adm")
    adm.put("/api/doc", params={"path": "tasks/ag1"}, json={"assignee": "ann", "status": "todo", "title": "T"}, headers=H)
    capsys.readouterr()
    manage.create_agent_token(type("A", (), {"name": "bot", "read": "products", "write": "tasks", "days": 5}))
    token = capsys.readouterr().out.split()[-1]
    bot = TestClient(app)
    auth = {"Authorization": "Bearer " + token}
    q = {"path": "tasks/ag1"}
    assert bot.get("/api/agent/doc", params=q).status_code == 401
    assert bot.get("/api/col", params={"path": "tasks"}, headers=auth).status_code == 401     # not a person's login
    assert bot.patch("/api/agent/doc", params=q, json={"status": "doing"}, headers=auth).status_code == 200
    data = bot.get("/api/agent/doc", params=q, headers=auth).json()["data"]
    assert data["status"] == "doing" and data["title"] == "T"
    assert bot.patch("/api/agent/doc", params=q, json={"status": "approved"}, headers=auth).status_code == 403
    assert bot.patch("/api/agent/doc", params={"path": "products/p"}, json={"a": 1}, headers=auth).status_code == 403
    assert bot.get("/api/agent/col", params={"path": "members"}, headers=auth).status_code == 403
    assert bot.delete("/api/agent/doc", params=q, headers=auth).status_code == 405
    manage.show_audit(type("A", (), {"limit": 20}))
    assert "agent:bot" in capsys.readouterr().out
    manage.revoke_agent_token(type("A", (), {"name": "bot"}))
    assert bot.get("/api/agent/doc", params=q, headers=auth).status_code == 401


# ---- Shared task pool: authorization, atomic consumption and BPMS creation

def test_member_can_add_to_pool_and_claim_once(env):
    ann, bob = client_as(env, "ann"), client_as(env, "bob")
    created = ann.post("/api/tasks/pool", json={"title": "Prepare pilot brief", "desc": "Collect evidence", "priority": "high"}, headers=H)
    assert created.status_code == 200, created.text
    item_id = created.json()["id"]
    pool_path = f"market/data/pool/{item_id}"
    assert bob.get("/api/doc", params={"path": pool_path}).json()["exists"] is True
    claimed = bob.post("/api/tasks/claim", json={"source": "pool", "id": item_id,
        "task": {"title": "Prepare pilot brief", "desc": "Collect evidence", "priority": "high"}}, headers=H)
    assert claimed.status_code == 200, claimed.text
    task_id = claimed.json()["id"]
    assert bob.get("/api/doc", params={"path": f"tasks/{task_id}"}).json()["data"]["assignee"] == "bob"
    assert ann.get("/api/doc", params={"path": f"tasks/{task_id}"}).status_code == 403
    assert bob.get("/api/doc", params={"path": pool_path}).json() == {"exists": False}
    duplicate = ann.post("/api/tasks/claim", json={"source": "pool", "id": item_id,
        "task": {"title": "Duplicate", "desc": ""}}, headers=H)
    assert duplicate.status_code == 404


def test_task_delegation_requires_explicit_permission(env):
    ann, bob, boss = client_as(env, "ann"), client_as(env, "bob"), client_as(env, "boss")
    item_id = ann.post("/api/tasks/pool", json={"title": "Delegated task"}, headers=H).json()["id"]
    payload = {"source": "pool", "id": item_id, "assignee": "bob", "task": {"title": "Delegated task", "desc": ""}}
    assert ann.post("/api/tasks/claim", json=payload, headers=H).status_code == 403
    assert boss.post("/api/tasks/claim", json=payload, headers=H).status_code == 200
    docs = bob.get("/api/col", params={"path": "tasks"}).json()["docs"]
    assert any(d["data"]["title"] == "Delegated task" for d in docs)


def test_owner_can_authorize_member_task_delegation(env):
    boss, ann, bob = client_as(env, "boss"), client_as(env, "ann"), client_as(env, "bob")
    assert boss.put("/api/doc", params={"path": "settings/task_assigners"}, json={"ids": ["ann"]}, headers=H).status_code == 200
    item_id = ann.post("/api/tasks/pool", json={"title": "Authorized delegation"}, headers=H).json()["id"]
    result = ann.post("/api/tasks/claim", json={"source": "pool", "id": item_id, "assignee": "bob",
        "task": {"title": "Authorized delegation", "desc": "A delegated task"}}, headers=H)
    assert result.status_code == 200, result.text
    docs = bob.get("/api/col", params={"path": "tasks"}).json()["docs"]
    assert any(d["data"]["title"] == "Authorized delegation" for d in docs)


def test_request_claim_updates_source_and_creates_bpms_task(env):
    adm, ann = client_as(env, "adm"), client_as(env, "ann")
    rid, path = "req-atomic-test", "market/data/requests/req-atomic-test"
    assert adm.put("/api/doc", params={"path": path}, json={"id": rid, "investor": "Example", "product": "P1", "status": "not sent"}, headers=H).status_code == 200
    result = ann.post("/api/tasks/claim", json={"source": "request", "id": rid,
        "task": {"title": "Contact Example", "desc": "Send intro", "due": "2026-12-10"}}, headers=H)
    assert result.status_code == 200, result.text
    source = adm.get("/api/doc", params={"path": path}).json()["data"]
    assert source["status"] == "taken" and source["taken_by"] == "ann"
    task = ann.get("/api/doc", params={"path": f"tasks/{result.json()['id']}"}).json()["data"]
    assert task["status"] == "todo" and task["assignee"] == "ann"


def test_direct_task_creation_respects_delegation_policy(env):
    ann, bob, boss = client_as(env, "ann"), client_as(env, "bob"), client_as(env, "boss")
    # Reset any owner-managed delegation grant created by an earlier test.
    assert boss.put("/api/doc", params={"path": "settings/task_assigners"}, json={"ids": []}, headers=H).status_code == 200
    own = ann.post("/api/tasks/create", json={"title": "Self task", "desc": "Do work"}, headers=H)
    assert own.status_code == 200, own.text
    assert ann.get("/api/doc", params={"path": f"tasks/{own.json()['id']}"}).status_code == 200
    assert ann.post("/api/tasks/create", json={"title": "Self task", "assignee": "bob"}, headers=H).status_code == 403
    delegated = boss.post("/api/tasks/create", json={"title": "Delegated", "assignee": "bob"}, headers=H)
    assert delegated.status_code == 200
    assert bob.get("/api/doc", params={"path": f"tasks/{delegated.json()['id']}"}).status_code == 200


def test_task_pool_endpoints_require_csrf(env):
    ann = client_as(env, "ann")
    assert ann.post("/api/tasks/pool", json={"title": "No CSRF"}).status_code == 403
    assert ann.post("/api/tasks/create", json={"title": "No CSRF"}).status_code == 403
    assert ann.post("/api/tasks/claim", json={"source": "pool", "id": "x"}).status_code == 403


def test_owner_creates_member_account(env):
    from fastapi.testclient import TestClient
    from server.app import app
    boss, adm, ann = (client_as(env, u) for u in ("boss", "adm", "ann"))
    data = {"name": "New Member", "email": "new-member@example.test", "password": "correct-horse-2"}
    assert TestClient(app).post("/api/users", json=data, headers=H).status_code == 401
    assert adm.post("/api/users", json=data, headers=H).status_code == 403
    assert ann.post("/api/users", json=data, headers=H).status_code == 403
    assert boss.post("/api/users", json=data).status_code == 403
    assert boss.post("/api/users", json={**data, "password": "short"}, headers=H).status_code == 400
    assert boss.get("/api/me").json()["skipRegister"] is True
    r = boss.post("/api/users", json=data, headers=H)
    assert r.status_code == 200, r.text
    assert boss.get("/api/me").json()["isOwner"] is True
    assert boss.post("/api/users", json=data, headers=H).status_code == 409
    new = TestClient(app)
    assert new.post("/api/login", json={"email": data["email"], "password": data["password"]}, headers=H).status_code == 200
    me = new.get("/api/me").json()
    assert me["id"] == r.json()["id"]
    assert me["role"] == "member" and not me["skipRegister"]

def test_owner_invitation_email_and_one_time_activation(env, monkeypatch):
    from fastapi.testclient import TestClient
    from server.app import app
    from server import alerts, db
    boss, ann = (client_as(env, u) for u in ("boss", "ann"))
    visitor = TestClient(app)
    email = "invited@example.test"
    sent = []
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://ipetro.example.test")
    monkeypatch.setattr(alerts, "send_invitation", lambda to, link: sent.append((to, link)) or "sent")
    assert visitor.post("/api/users/invite", json={"email": email}, headers=H).status_code == 401
    assert ann.post("/api/users/invite", json={"email": email}, headers=H).status_code == 403
    assert boss.post("/api/users/invite", json={"email": email}).status_code == 403
    assert boss.post("/api/users/invite", json={"email":"ann@x.io"}, headers=H).status_code == 409
    r = boss.post("/api/users/invite", json={"email": email}, headers=H)
    assert r.status_code == 200 and r.json()["delivery"] == "sent"
    link = r.json()["link"]
    assert sent == [(email, link)] and link.startswith("https://ipetro.example.test/invite#")
    token = link.split("#")[1]
    assert visitor.get("/invite").status_code == 200
    assert visitor.post("/api/users/accept-invite", json={"token":token,"name":"Invited Person","password":"short"},headers=H).status_code == 400
    data = {"token":token,"name":"Invited Person","password":"test-password-12"}
    with db.pool().connection() as c:
        stored = c.execute("SELECT token_hash FROM user_invitations WHERE email=%s",(email,)).fetchone()[0]
        assert stored != token
    assert visitor.post("/api/users/accept-invite", json=data, headers=H).status_code == 200
    assert visitor.post("/api/users/accept-invite", json=data, headers=H).status_code == 410
    assert visitor.post("/api/login", json={"email":email,"password":data["password"]},headers=H).status_code == 200
    assert visitor.get("/api/me").json()["role"] == "member"
    assert boss.get("/api/me").json()["isOwner"]
    monkeypatch.delenv("PUBLIC_BASE_URL")
    manual=boss.post("/api/users/invite",json={"email":"manual@example.test"},headers=H).json()
    assert manual["delivery"] == "public_url_required" and manual["link"].startswith("/invite#")

def test_invitation_over_real_starttls_smtp(env, monkeypatch, tmp_path):
    """Exercise the actual SMTP transport with a sandbox-only encrypted mail receiver."""
    import shutil
    import socketserver
    import ssl
    import subprocess
    import threading
    from email import policy
    from email.parser import BytesParser

    openssl = shutil.which("openssl")
    if not openssl and os.name == "nt":
        candidate = r"C:\Program Files\Git\usr\bin\openssl.exe"
        if os.path.isfile(candidate):
            openssl = candidate
    if not openssl:
        pytest.skip("openssl required for disposable TLS certificate")
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                    "-keyout", str(key), "-out", str(cert), "-days", "1",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"],
                   check=True, capture_output=True)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(cert, key)
    received = []
    class Receiver(socketserver.BaseRequestHandler):
        def handle(self):
            conn = self.request
            stream = conn.makefile("rb")
            def say(data):
                conn.sendall(data + b"\r\n")
            secure = False
            say(b"220 sandbox SMTP")
            try:
                while True:
                    line = stream.readline()
                    if not line:
                        break
                    cmd = line.strip().upper()
                    if cmd.startswith(b"EHLO"):
                        say(b"250-localhost")
                        say(b"250 AUTH PLAIN" if secure else b"250 STARTTLS")
                    elif cmd == b"STARTTLS":
                        say(b"220 Ready")
                        stream.close()
                        conn = tls.wrap_socket(conn, server_side=True)
                        stream = conn.makefile("rb")
                        secure = True
                    elif cmd.startswith(b"AUTH PLAIN") and secure:
                        say(b"235 Authenticated")
                    elif cmd.startswith(b"MAIL FROM") or cmd.startswith(b"RCPT TO"):
                        say(b"250 OK")
                    elif cmd == b"DATA":
                        say(b"354 End with dot")
                        parts = []
                        while True:
                            part = stream.readline()
                            if part in (b".\r\n", b""):
                                break
                            parts.append(part[1:] if part.startswith(b"..") else part)
                        received.append((secure, BytesParser(policy=policy.default).parsebytes(b"".join(parts))))
                        say(b"250 Message accepted")
                    elif cmd == b"QUIT":
                        say(b"221 Bye")
                        break
                    else:
                        say(b"250 OK")
            finally:
                stream.close()
                conn.close()

    with socketserver.TCPServer(("127.0.0.1", 0), Receiver) as sink:
        worker = threading.Thread(target=sink.serve_forever, daemon=True)
        worker.start()
        try:
            monkeypatch.setenv("SSL_CERT_FILE", str(cert))
            monkeypatch.setenv("SMTP_HOST", "localhost")
            monkeypatch.setenv("SMTP_PORT", str(sink.server_address[1]))
            monkeypatch.setenv("SMTP_USER", "sender@example.test")
            monkeypatch.setenv("SMTP_PASSWORD", "sandbox-only-password")
            monkeypatch.setenv("PUBLIC_BASE_URL", "https://ipetro.example.test")
            boss = client_as(env, "boss")
            r = boss.post("/api/users/invite", json={"email":"smtp-receiver@example.test"}, headers=H)
            assert r.status_code == 200 and r.json()["delivery"] == "sent", r.text
            assert len(received) == 1
            secure, message = received[0]
            assert secure and message["To"] == "smtp-receiver@example.test"
            assert message["From"] == "sender@example.test"
            assert r.json()["link"] in message.get_body().get_content()
            from fastapi.testclient import TestClient
            from server.app import app
            token=r.json()["link"].split("#")[1]
            assert TestClient(app).post("/api/users/accept-invite",json={"token":token,"name":"Sandbox Person","password":"test-password-12"},headers=H).status_code == 200
        finally:
            sink.shutdown()
            worker.join(timeout=3)

def test_owner_account_directory(env):
    boss, ann = client_as(env, "boss"), client_as(env, "ann")
    assert ann.get("/api/users").status_code == 403
    new = {"name":"Directory Member","email":"directory-member@example.test","password":"test-password-12"}
    assert boss.post("/api/users", json=new, headers=H).status_code == 200
    data=boss.get("/api/users").json()
    acct=next(a for a in data["accounts"] if a["email"]==new["email"])
    assert acct["active"] and acct["role"]=="member" and not acct["profile_complete"]
    assert "pw_hash" not in acct and "password" not in acct

def test_invitation_delivery_queue(env, monkeypatch):
    from server import invitation_mailer
    boss=client_as(env,"boss")
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    monkeypatch.delenv("INVITATION_LAN_BASE_URL", raising=False)
    email="queue-member@example.test"
    r=boss.post("/api/users/invite",json={"email":email},headers=H)
    assert r.status_code==200
    assert any(x["email"]==email for x in invitation_mailer.list_pending())
    monkeypatch.setattr(invitation_mailer,"check_lan",lambda base:base)
    claim=invitation_mailer.claim(email,"http://10.0.0.1:8088")
    assert claim["link"].startswith("http://10.0.0.1:8088/invite#")
    assert not any(x["email"]==email for x in invitation_mailer.list_pending())
    with pytest.raises(ValueError): invitation_mailer.claim(email,"http://10.0.0.1:8088")
    assert invitation_mailer.mark_sent(email,claim["claim_id"],"gmail-test-id")
    info=next(x for x in boss.get("/api/users").json()["invitations"] if x["email"]==email)
    assert info["delivery"]=="sent" and info["channel"]=="gmail" and info["delivered_at"]

def test_short_login_retry_preserves_aggregate_security(env, monkeypatch):
    import importlib
    module=importlib.import_module("server.app")
    from fastapi.testclient import TestClient
    clock=1000000.0
    monkeypatch.setattr(module,"_fails",{})
    pair=("pair","test-ip","test@example.test")
    ip=("ip","test-ip")
    module._fails[pair]=[clock]*5
    assert module._retry_after(pair,now=clock)==120
    assert module._retry_after(pair,now=clock+119)==1
    assert module._retry_after(pair,now=clock+120)==0
    module._fails[ip]=[clock]*20
    assert module._retry_after(ip,now=clock+120)==480
    anon=TestClient(module.app)
    data={"email":"test-retry@example.test", "password":"wrong"}
    for _ in range(5):
        assert anon.post("/api/login",json=data,headers=H).status_code==401
    r=anon.post("/api/login",json=data,headers=H)
    assert r.status_code==429 and 1<=int(r.headers["Retry-After"])<=120
