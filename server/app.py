"""iPetro server: PostgreSQL + REST API + session login + live updates, serving the unchanged dashboard.

The dashboard (platform/index.html) talks to `window.claude` (db, user, assets, downloads) that claude.ai provides.
shim.js implements the same interface against this API, so the page needs no change. sample (Claude scoring) is on only when
ANTHROPIC_API_KEY is set (see server/sample.py: api.anthropic.com may need a relay from Iranian servers).
"""
import asyncio
import json
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from psycopg.types.json import Jsonb

from . import agents, alerts, audit, db, rules, sample, security

ROOT = Path(__file__).resolve().parent
PAGE = Path(os.environ.get("PLATFORM_HTML", ROOT.parent / "platform" / "index.html"))
DATA_DIR = ROOT.parent / "data"
DASHBOARD_DATA_ACCESS = {
    "articles_export/article_registry.json": "articles",
    "articles_gmail_decision_audit_2026-12-17.json": "articles",
    "articles_email_status.json": "articles",
    "articles_worklist.json": "articles",
    "articles_correction_tasks.json": "articles",
    "article_drafts.json": "articles",
    "ai_in_turkey.json": "market",
}
GUIDE_PDF = ROOT.parent / "docs" / "ipetro" / "iPetro-User-Guide.pdf"
COOKIE = "ppt_session"
SESSION_DAYS = int(os.environ.get("SESSION_DAYS", "14"))
SECURE = os.environ.get("COOKIE_SECURE", "1") != "0"        # set COOKIE_SECURE=0 only for plain-http testing
OPEN_ACCESS = os.environ.get("OPEN_ACCESS", "0") == "1"     # no password: every member picks their own name, including on this PC
MAX_UPLOAD = int(os.environ.get("MAX_UPLOAD_MB", "20")) * 1024 * 1024
CSRF_HEADER = "x-requested-with"

_subs: set = set()
_loop = None


@asynccontextmanager
async def lifespan(app):
    global _loop
    _loop = asyncio.get_running_loop()
    db.init_schema()
    yield
    db.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(security.SecurityHeaders)


def publish(event: dict):
    """Called from worker threads after a write; wakes every open SSE stream."""
    if _loop is None:
        return
    msg = json.dumps(event)
    for q in list(_subs):
        _loop.call_soon_threadsafe(q.put_nowait, msg)


# ------------------------------------------------------------------ auth
_fails: dict = {}


# Ordinary typos are limited to five attempts per two minutes; retain longer
# aggregate IP/account limits to resist distributed guessing and password spraying.
LIMITS = {"pair": 5, "ip": 20, "email": 30, "reg": 8}
WINDOW_SECONDS = {"pair": 120, "ip": 600, "email": 600, "reg": 600}


def _retry_after(key, now=None):
    import math
    now = time.time() if now is None else now
    window = WINDOW_SECONDS[key[0]]
    limit = LIMITS[key[0]]
    hits = sorted(t for t in _fails.get(key, []) if now - t < window)
    if hits:
        _fails[key] = hits
    else:
        _fails.pop(key, None)
    if len(hits) < limit:
        return 0
    return max(1, math.ceil(hits[len(hits) - limit] + window - now))


def _throttled(key):
    return _retry_after(key) > 0


def _session_user(request: Request):
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    with db.pool().connection() as c:
        row = c.execute(
            "SELECT u.id, u.email, u.name, u.role FROM sessions s JOIN users u ON u.id = s.user_id "
            "WHERE s.token_hash = %s AND s.expires > now() AND u.active", (security.token_hash(token),)).fetchone()
    if not row:
        return None
    access_paths = ["settings/" + name for name in set(rules.TAB_ACCESS_DOCS.values()) | {"phonebook_access"}]
    with db.pool().connection() as c:
        access_rows = c.execute("SELECT path, data FROM docs WHERE path = ANY(%s)", (access_paths,)).fetchall()
        member_row = c.execute("SELECT data FROM docs WHERE path = %s", ("members/" + row[0],)).fetchone()
    member_data = member_row[0] if member_row and isinstance(member_row[0], dict) else {}
    access_docs = {path.rsplit("/", 1)[-1]: (data if isinstance(data, dict) else {}) for path, data in access_rows}
    phonebook_ids = access_docs.get("phonebook_access", {}).get("ids", [])
    tab_access = {module: [] for module in rules.DEFAULT_RESTRICTED_TABS}
    for module, doc_name in rules.TAB_ACCESS_DOCS.items():
        if doc_name in access_docs:
            tab_access[module] = access_docs[doc_name].get("ids", []) or []
    return {"id": row[0], "email": row[1], "name": row[2], "role": row[3],
            "phonebook_ids": phonebook_ids if isinstance(phonebook_ids, list) else [],
            "tab_access": {k: v for k, v in tab_access.items() if isinstance(v, list)},
            "member_role": member_data.get("role"),
            "letters_access": bool(member_data.get("letters_access"))}


def _issue_session(response: Response, user_id: str, ip: str):
    token = security.new_token()
    with db.pool().connection() as c:
        c.execute("INSERT INTO sessions (token_hash, user_id, expires) VALUES (%s, %s, %s)",
                  (security.token_hash(token), user_id, datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)))
        audit.record(c, user_id, "login", None, ip)
    response.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax", secure=SECURE, path="/")


def current_user(request: Request):
    user = _session_user(request)
    if user:
        return user
    raise HTTPException(401, "login required")


def csrf(request: Request):
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get(CSRF_HEADER) != "ppt":
        raise HTTPException(403, "missing X-Requested-With")


@app.post("/api/login")
async def login(request: Request, response: Response):
    csrf(request)
    body = await request.json()
    email = str(body.get("email", "")).strip().lower()
    ip = audit.client_ip(request)
    keys = [("pair", ip, email), ("ip", ip), ("email", email)]
    retry_after = max(_retry_after(k) for k in keys)
    if retry_after:
        raise HTTPException(429, "too many attempts", headers={"Retry-After": str(retry_after)})
    with db.pool().connection() as c:
        row = c.execute("SELECT id, pw_hash FROM users WHERE lower(email) = %s AND active", (email,)).fetchone()
        ok = security.verify_password(str(body.get("password", "")), row[1] if row else security.hash_password("x"))
        if not (row and ok):
            for k in keys:
                _fails.setdefault(k, []).append(time.time())
            audit.log(None, "login_failed", email[:200], ip)       # own connection: kept although this one rolls back
            raise HTTPException(401, "wrong email or password")
        token = security.new_token()
        c.execute("INSERT INTO sessions (token_hash, user_id, expires) VALUES (%s, %s, %s)",
                  (security.token_hash(token), row[0], datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)))
        c.execute("DELETE FROM sessions WHERE expires < now()")
        c.execute("DELETE FROM audit WHERE at < now() - interval '180 days'")
        audit.record(c, row[0], "login", None, ip)
    _fails.pop(keys[0], None)
    response.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax", secure=SECURE, path="/")
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    csrf(request)
    token = request.cookies.get(COOKIE)
    if token:
        with db.pool().connection() as c:
            c.execute("DELETE FROM sessions WHERE token_hash = %s", (security.token_hash(token),))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


def _has_member(uid: str) -> bool:
    with db.pool().connection() as c:
        return c.execute("SELECT 1 FROM docs WHERE path = %s", (f"members/{uid}",)).fetchone() is not None


@app.get("/api/me")
def me(user=Depends(current_user)):
    # people who already have a member profile are not asked again; a new account still fills the form
    skip = bool(user["role"] == "owner" or (OPEN_ACCESS and _has_member(user["id"])))
    return {"id": user["id"], "name": user["name"], "isOwner": user["role"] == "owner",
            "canEdit": user["role"] in ("owner", "admin"), "role": user["role"],
            "skipRegister": skip}


@app.get("/api/users")
def owner_accounts(user=Depends(current_user)):
    if user["role"] != "owner" or OPEN_ACCESS:
        raise HTTPException(403, "authenticated owner required")
    with db.pool().connection() as c:
        rows = c.execute("SELECT u.id, u.name, u.email, u.role, u.active, "
                         "EXISTS(SELECT 1 FROM docs WHERE path='members/' || u.id) "
                         "FROM users u WHERE u.id <> 'u_guest' ORDER BY u.created").fetchall()
        pending = c.execute("SELECT email, expires, delivery_status, delivered_at, delivery_channel FROM user_invitations "
                            "WHERE expires>now() ORDER BY expires DESC").fetchall()
    return {"accounts": [{"id": i, "name": n, "email": e, "role": r, "active": a, "profile_complete": p}
                         for i,n,e,r,a,p in rows],
            "invitations": [{"email": e, "expires": x.isoformat(), "delivery": d, "delivered_at": at.isoformat() if at else None, "channel": channel} for e,x,d,at,channel in pending]}


@app.post("/api/users")
async def create_account(request: Request, user=Depends(current_user)):
    """Create a login account without replacing the owner's session."""
    csrf(request)
    if user["role"] != "owner" or OPEN_ACCESS:
        raise HTTPException(403, "authenticated owner required")
    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise ValueError
        name, email, password = (body.get(k, "") for k in ("name", "email", "password"))
        if not all(isinstance(v, str) for v in (name, email, password)):
            raise ValueError
    except Exception:
        raise HTTPException(400, "invalid account details")
    name = " ".join(name.split())
    email = email.strip().lower()
    if not (2 <= len(name) <= 80 and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
            and len(email) <= 254 and 10 <= len(password) <= 256):
        raise HTTPException(400, "valid name, email and password of at least 10 characters required")
    uid = "u_" + secrets.token_hex(8)
    with db.pool().connection() as c:
        row = c.execute(
            "INSERT INTO users (id, email, name, pw_hash, role) VALUES (%s, %s, %s, %s, 'member') "
            "ON CONFLICT (email) DO NOTHING RETURNING id",
            (uid, email, name, security.hash_password(password)),
        ).fetchone()
        if not row:
            raise HTTPException(409, "email already registered")
        audit.record(c, user["id"], "create_user", uid, audit.client_ip(request))
    return {"id": uid, "name": name, "email": email}


@app.post("/api/users/invite")
async def invite_account(request: Request, user=Depends(current_user)):
    csrf(request)
    if user["role"] != "owner" or OPEN_ACCESS:
        raise HTTPException(403, "authenticated owner required")
    try:
        body = await request.json()
        email = body.get("email", "").strip().lower()
    except Exception:
        raise HTTPException(400, "invalid email")
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(400, "invalid email")
    token = security.new_token()
    with db.pool().connection() as c:
        if c.execute("SELECT 1 FROM users WHERE lower(email) = %s", (email,)).fetchone():
            raise HTTPException(409, "email already registered")
        c.execute("INSERT INTO user_invitations (email, token_hash, expires, created_by) "
                  "VALUES (%s, %s, now() + interval '72 hours', %s) ON CONFLICT (email) DO UPDATE SET "
                  "token_hash=EXCLUDED.token_hash, expires=EXCLUDED.expires, created_by=EXCLUDED.created_by, "
                  "delivery_status='pending', delivered_at=NULL, delivery_channel=NULL, provider_message_id=NULL",
                  (email, security.token_hash(token), user["id"]))
        audit.record(c, user["id"], "invite_user", None, audit.client_ip(request))
    # The token lives in the URL fragment so the web server never logs it.
    path = "/invite#" + token
    base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
    from urllib.parse import urlsplit
    try:
        url = urlsplit(base)
        public = (url.scheme == "https" and url.hostname and url.hostname not in ("localhost", "127.0.0.1", "::1")
                  and not url.username and not url.password and not url.path and not url.query and not url.fragment)
    except ValueError:
        public = False
    # Explicit LAN option is for a trusted private network only. Never infer an address from the Host header.
    lan_base = os.environ.get("INVITATION_LAN_BASE_URL", "").rstrip("/")
    from ipaddress import ip_address, ip_network
    try:
        lan = urlsplit(lan_base)
        ip = ip_address(lan.hostname or "")
        private_lan = (lan.scheme in ("http", "https") and ip.version == 4
                       and any(ip in ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
                       and not lan.username and not lan.password and not lan.path and not lan.query and not lan.fragment)
    except ValueError:
        private_lan = False
    link = (base if public else lan_base if private_lan else "") + path
    delivery = await asyncio.to_thread(alerts.send_invitation, email, link) if public or private_lan else "public_url_required"
    with db.pool().connection() as c:
        c.execute("UPDATE user_invitations SET delivery_status=%s, delivered_at=CASE WHEN %s='sent' THEN now() ELSE NULL END, "
                  "delivery_channel=CASE WHEN %s='sent' THEN 'smtp' ELSE NULL END WHERE token_hash=%s",
                  (delivery, delivery, delivery, security.token_hash(token)))
    return {"delivery": delivery, "link": link, "expires_hours": 72}


@app.get("/invite", response_class=HTMLResponse)
def invitation_page():
    return HTMLResponse((ROOT / "invite.html").read_text(encoding="utf-8"),
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@app.post("/api/users/accept-invite")
async def accept_invitation(request: Request):
    csrf(request)
    if OPEN_ACCESS:
        raise HTTPException(404, "not available")
    try:
        body = await request.json()
        token, name, password = (body.get(k, "") for k in ("token", "name", "password"))
        if not all(isinstance(v, str) for v in (token, name, password)):
            raise ValueError
    except Exception:
        raise HTTPException(400, "invalid invitation")
    name = " ".join(name.split())
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token) or not (2 <= len(name) <= 80 and 10 <= len(password) <= 256):
        raise HTTPException(400, "invalid invitation details")
    uid = "u_" + secrets.token_hex(8)
    with db.pool().connection() as c:
        row = c.execute("SELECT email FROM user_invitations WHERE token_hash=%s AND expires>now() FOR UPDATE",
                        (security.token_hash(token),)).fetchone()
        if not row:
            raise HTTPException(410, "expired or invalid invitation")
        created = c.execute("INSERT INTO users (id,email,name,pw_hash,role) VALUES (%s,%s,%s,%s,'member') "
                            "ON CONFLICT (email) DO NOTHING RETURNING id",
                            (uid, row[0], name, security.hash_password(password))).fetchone()
        if not created:
            raise HTTPException(409, "email already registered")
        c.execute("DELETE FROM user_invitations WHERE token_hash=%s", (security.token_hash(token),))
        audit.record(c, uid, "accept_invite", None, audit.client_ip(request))
    return {"ok": True}


def _people():
    with db.pool().connection() as c:
        return c.execute(
            "SELECT u.id, COALESCE(NULLIF(d.data->>'full_name',''), u.name) "
            "FROM users u LEFT JOIN docs d ON d.path = 'members/' || u.id "
            "WHERE u.active AND u.id <> 'u_guest' ORDER BY 2"
        ).fetchall()


def _h(value: str) -> str:
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def _norm_name(name: str) -> str:
    name = re.sub(r"[\u200c\u200d]", "", name or "")
    return re.sub(r"\s+", " ", name).strip().casefold()


def _picker_page():
    buttons = "".join(
        '<button type="button" data-id="{0}">{1}</button>'.format(_h(i), _h(n or i))
        for i, n in _people()
    )
    return """<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>ورود به iPetro</title>
<style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f6f4f2;color:#1d1a19;font-family:Tahoma,sans-serif;padding:16px}
main{width:100%;max-width:420px;background:#fff;border:1px solid #d9d3cf;border-radius:12px;padding:24px}
h1{margin:0 0 4px;font-size:22px}p{margin:0 0 16px;color:#615b59;font-size:14px}
button,input{display:block;width:100%;box-sizing:border-box;margin:8px 0;padding:12px;border:1px solid #d9d3cf;border-radius:8px;background:#fff;font:inherit;font-size:16px}
button{cursor:pointer;text-align:right}button:hover{border-color:#d12a1f}
hr{border:0;border-top:1px solid #d9d3cf;margin:16px 0}#err{color:#d12a1f;min-height:18px;font-size:13px}
</style></head><body><main><h1>iPetro</h1>
<p>نام خود را بزنید تا با همان حساب وارد داشبورد شوید.</p>
__BUTTONS__
<hr>
<p>تازه‌وارد هستید؟ نام و نام خانوادگی را بنویسید و ثبت‌نام کنید. رمز لازم نیست.</p>
<form id="reg"><input name="name" required maxlength="80" autocomplete="name" placeholder="نام و نام خانوادگی">
<button type="submit">ثبت‌نام و ورود</button></form>
<div id="err"></div></main>
<script>
document.querySelectorAll("button[data-id]").forEach(function(b){
  b.addEventListener("click", async function(){
    b.disabled=true; document.getElementById("err").textContent="";
    try{
      var r=await fetch("/api/enter",{method:"POST",credentials:"same-origin",
        headers:{"Content-Type":"application/json","X-Requested-With":"ppt"},
        body:JSON.stringify({id:b.getAttribute("data-id")})});
      if(r.ok){ location.href="/"; return; }
    }catch(e){}
    document.getElementById("err").textContent="ورود انجام نشد. اتصال را بررسی کنید.";
    b.disabled=false;
  });
});
document.getElementById("reg").addEventListener("submit", async function(ev){
  ev.preventDefault();
  var btn=ev.target.querySelector("button"), name=ev.target.name.value.trim();
  btn.disabled=true; document.getElementById("err").textContent="";
  try{
    var r=await fetch("/api/register",{method:"POST",credentials:"same-origin",
      headers:{"Content-Type":"application/json","X-Requested-With":"ppt"},
      body:JSON.stringify({name:name})});
    if(r.ok){ location.href="/"; return; }
    var msg="ثبت‌نام انجام نشد.";
    if(r.status===409) msg="این نام قبلاً ثبت شده است. همان نام را از فهرست بالا انتخاب کنید.";
    else if(r.status===400) msg="نام و نام خانوادگی را کامل بنویسید.";
    else if(r.status===429) msg="تعداد تلاش زیاد است. چند دقیقه بعد دوباره امتحان کنید.";
    document.getElementById("err").textContent=msg;
  }catch(e){
    document.getElementById("err").textContent="ثبت‌نام انجام نشد. اتصال را بررسی کنید.";
  }
  btn.disabled=false;
});
</script></body></html>""".replace("__BUTTONS__", buttons)


@app.post("/api/enter")
async def enter(request: Request, response: Response):
    """Passwordless entry for an existing member. Used only while OPEN_ACCESS is on."""
    if not OPEN_ACCESS:
        raise HTTPException(404, "not available")
    csrf(request)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "body must be an object")
    uid = str((body or {}).get("id") or "")
    if not re.fullmatch(r"[A-Za-z0-9_\-]{1,80}", uid) or uid == "u_guest":
        raise HTTPException(400, "unknown member")
    with db.pool().connection() as c:
        row = c.execute("SELECT id FROM users WHERE id = %s AND active", (uid,)).fetchone()
    if not row:
        raise HTTPException(404, "unknown member")
    _issue_session(response, uid, audit.client_ip(request))
    return {"ok": True}


@app.post("/api/register")
async def register(request: Request, response: Response):
    """Create a member from a name. No password. The profile form opens after they enter."""
    if not OPEN_ACCESS:
        raise HTTPException(404, "not available")
    csrf(request)
    ip = audit.client_ip(request)
    key = ("reg", ip)
    if _throttled(key):
        raise HTTPException(429, "too many attempts, try again in 10 minutes")
    _fails.setdefault(key, []).append(time.time())
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "body must be an object")
    name = re.sub(r"\s+", " ", str((body or {}).get("name") or "")).strip()
    folded = _norm_name(name)
    if len(folded) < 2 or len(name) > 80 or re.search(r"[<>\x00-\x1f]", name):
        raise HTTPException(400, "name required")
    with db.pool().connection() as c:
        rows = c.execute(
            "SELECT u.name, COALESCE(d.data->>'full_name','') "
            "FROM users u LEFT JOIN docs d ON d.path = 'members/' || u.id "
            "WHERE u.active AND u.id <> 'u_guest'"
        ).fetchall()
        if any(_norm_name(existing) == folded or _norm_name(full) == folded for existing, full in rows):
            raise HTTPException(409, "name already registered")
        uid = "u_" + secrets.token_hex(8)
        email = f"reg-{secrets.token_hex(6)}@members.local"
        c.execute(
            "INSERT INTO users (id, email, name, pw_hash, role) VALUES (%s, %s, %s, %s, 'member')",
            (uid, email, name, security.hash_password(secrets.token_urlsafe(24))),
        )
        audit.record(c, uid, "register", None, ip)
    _issue_session(response, uid, ip)
    return {"ok": True}


# ------------------------------------------------------------------ documents
def _path(path: str, want_doc: bool):
    try:
        if rules.is_doc(path) != want_doc:
            raise ValueError
        return path.strip("/")
    except ValueError:
        raise HTTPException(400, "bad path")


@app.get("/api/doc")
def get_doc(path: str, user=Depends(current_user)):
    path = _path(path, True)
    with db.pool().connection() as c:
        row = c.execute("SELECT data FROM docs WHERE path = %s", (path,)).fetchone()
    if row is None:
        if not rules.can_read(user, path):
            raise HTTPException(403, "forbidden")
        return {"exists": False}
    if not rules.can_read(user, path, row[0]):
        raise HTTPException(403, "forbidden")
    return {"exists": True, "id": path.split("/")[-1], "data": row[0]}


@app.get("/api/col")
def get_col(path: str, user=Depends(current_user)):
    path = _path(path, False)
    with db.pool().connection() as c:
        rows = c.execute("SELECT id, data FROM docs WHERE parent = %s ORDER BY id", (path,)).fetchall()
    return {"docs": [{"id": i, "data": d} for i, d in rows if rules.can_read(user, f"{path}/{i}", d)]}


@app.put("/api/doc")
async def put_doc(request: Request, path: str, user=Depends(current_user)):
    csrf(request)
    path = _path(path, True)
    raw = await request.body()
    if len(raw) > rules.MAX_DOC_BYTES:
        raise HTTPException(413, "document too large")
    try:
        data = json.loads(raw)
        assert isinstance(data, dict)
    except Exception:
        raise HTTPException(400, "body must be a JSON object")
    with db.pool().connection() as c:
        old = c.execute("SELECT data FROM docs WHERE path = %s", (path,)).fetchone()
        if not rules.can_write(user, path, old[0] if old else None, data):
            raise HTTPException(403, "forbidden")
        c.execute("INSERT INTO docs (path, parent, id, data, updated_by) VALUES (%s, %s, %s, %s, %s) "
                  "ON CONFLICT (path) DO UPDATE SET data = EXCLUDED.data, updated = now(), updated_by = EXCLUDED.updated_by",
                  (path, rules.parent_of(path), path.split("/")[-1], Jsonb(data), user["id"]))
        audit.record(c, user["id"], "write", path, audit.client_ip(request))
    publish({"path": path, "parent": rules.parent_of(path)})
    alerts.on_write(path, old[0] if old else None, data)
    return {"ok": True}


@app.delete("/api/doc")
def delete_doc(request: Request, path: str, user=Depends(current_user)):
    csrf(request)
    path = _path(path, True)
    with db.pool().connection() as c:
        old = c.execute("SELECT data FROM docs WHERE path = %s", (path,)).fetchone()
        if old is None:
            return {"ok": True}
        if not rules.can_write(user, path, old[0], None):
            raise HTTPException(403, "forbidden")
        c.execute("DELETE FROM docs WHERE path = %s", (path,))
        audit.record(c, user["id"], "delete", path, audit.client_ip(request))
        segs = path.split("/")
        if segs[0] == "members" and len(segs) == 2 and user["role"] == "owner" and segs[1] != user["id"]:
            # a removed person loses access at once; "python -m server.manage activate-user" restores it
            if c.execute("UPDATE users SET active = false WHERE id = %s AND role <> 'owner'", (segs[1],)).rowcount:
                c.execute("DELETE FROM sessions WHERE user_id = %s", (segs[1],))
    publish({"path": path, "parent": rules.parent_of(path)})
    return {"ok": True}



# ------------------------------------------------------------------ BPMS task operations
def _task_assign_allowed(c, user):
    """Owner/admin or a member explicitly listed by the owner may delegate tasks."""
    if user["role"] in ("owner", "admin"):
        return True
    row = c.execute("SELECT data FROM docs WHERE path = %s", ("settings/task_assigners",)).fetchone()
    ids = (row[0] or {}).get("ids", []) if row else []
    return user["id"] in ids


def _task_text(body, key, limit, default=""):
    value = body.get(key, default)
    if not isinstance(value, str):
        raise HTTPException(400, key + " must be text")
    value = value.strip()
    if len(value) > limit:
        raise HTTPException(400, key + " is too long")
    return value


@app.post("/api/tasks/create")
async def create_task(request: Request, user=Depends(current_user)):
    """Create a BPMS task for yourself, or delegate when the owner has granted that right."""
    csrf(request)
    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise ValueError
    except Exception:
        raise HTTPException(400, "body must be an object")
    title, desc = _task_text(body, "title", 500), _task_text(body, "desc", 20000)
    if not title:
        raise HTTPException(400, "title is required")
    assignee = _task_text(body, "assignee", 200, user["id"]) or user["id"]
    now, task_id = datetime.now(timezone.utc).isoformat(), "task_" + secrets.token_urlsafe(12)
    path = "tasks/" + task_id
    with db.pool().connection() as c:
        if assignee != user["id"] and not _task_assign_allowed(c, user):
            raise HTTPException(403, "task delegation is not permitted")
        member = c.execute("SELECT name FROM users WHERE id = %s AND active", (assignee,)).fetchone()
        if not member:
            raise HTTPException(404, "assignee not found")
        data = {"id":task_id,"title":title,"desc":desc,"assignee":assignee,
                "assignee_name":member[0] or _task_text(body,"assignee_name",200,""),
                "created_by":user["id"],"team":_task_text(body,"team",80,"ai") or "ai",
                "priority":_task_text(body,"priority",30,"normal") or "normal",
                "due":_task_text(body,"due",10),"status":"todo","type":"task",
                "blocked":False,"points":None,"sprint":"","created":now,"updated":now}
        c.execute("INSERT INTO docs (path,parent,id,data,updated_by) VALUES (%s,%s,%s,%s,%s)",
                  (path,"tasks",task_id,Jsonb(data),user["id"]))
        audit.record(c,user["id"],"task_create",path,audit.client_ip(request))
    publish({"path":path,"parent":"tasks"})
    return {"ok":True,"id":task_id,"assignee":assignee}


@app.post("/api/tasks/pool")
async def add_task_to_pool(request: Request, user=Depends(current_user)):
    """Add a task to the shared queue without granting general write access to market records."""
    csrf(request)
    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise ValueError
    except Exception:
        raise HTTPException(400,"body must be an object")
    title = _task_text(body,"title",500)
    if not title:
        raise HTTPException(400,"title is required")
    now, task_id = datetime.now(timezone.utc).isoformat(), "task_" + secrets.token_urlsafe(10)
    path, desc = "market/data/pool/" + task_id, _task_text(body,"desc",20000)
    data = {"id":task_id,"title":title,"desc":desc,"note":desc,
            "investor":_task_text(body,"investor",300),"investor_id":_task_text(body,"investor_id",200),
            "product":_task_text(body,"product",300),"country":_task_text(body,"country",120),
            "channel":_task_text(body,"channel",1000),"priority":_task_text(body,"priority",30,"normal") or "normal",
            "due":_task_text(body,"due",10),"created_by":user["id"],"created":now,"updated":now,"src":"universal"}
    with db.pool().connection() as c:
        c.execute("INSERT INTO docs (path,parent,id,data,updated_by) VALUES (%s,%s,%s,%s,%s)",
                  (path,"market/data/pool",task_id,Jsonb(data),user["id"]))
        audit.record(c,user["id"],"task_pool_add",path,audit.client_ip(request))
    publish({"path":path,"parent":"market/data/pool"})
    return {"ok":True,"id":task_id}


@app.post("/api/tasks/claim")
async def claim_task(request: Request, user=Depends(current_user)):
    """Atomically convert a queue/request item into exactly one BPMS task."""
    csrf(request)
    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise ValueError
    except Exception:
        raise HTTPException(400,"body must be an object")
    source = body.get("source")
    if source not in ("pool","request"):
        raise HTTPException(400,"source must be pool or request")
    source_id = body.get("id")
    if not isinstance(source_id,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",source_id):
        raise HTTPException(400,"invalid queue item id")
    task_input = body.get("task") or {}
    if not isinstance(task_input,dict):
        raise HTTPException(400,"task must be an object")
    title, desc = _task_text(task_input,"title",500), _task_text(task_input,"desc",20000)
    if not title:
        raise HTTPException(400,"title is required")
    assignee = _task_text(body,"assignee",200,user["id"]) or user["id"]
    now, task_id = datetime.now(timezone.utc).isoformat(), "outreach_" + source_id
    task_path = "tasks/" + task_id
    source_path = ("market/data/pool/" if source=="pool" else "market/data/requests/") + source_id
    with db.pool().connection() as c:
        if assignee != user["id"] and not _task_assign_allowed(c,user):
            raise HTTPException(403,"task delegation is not permitted")
        member = c.execute("SELECT name FROM users WHERE id=%s AND active",(assignee,)).fetchone()
        if not member:
            raise HTTPException(404,"assignee not found")
        source_row = c.execute("SELECT data FROM docs WHERE path=%s FOR UPDATE",(source_path,)).fetchone()
        if not source_row:
            raise HTTPException(404,"queue item is no longer available")
        source_data = source_row[0] or {}
        if source=="request" and source_data.get("status")!="not sent":
            raise HTTPException(409,"request is no longer available")
        if c.execute("SELECT 1 FROM docs WHERE path=%s",(task_path,)).fetchone():
            raise HTTPException(409,"a BPMS task already exists for this item")
        data = {"id":task_id,"title":title,"desc":desc,"assignee":assignee,
                "assignee_name":member[0] or _task_text(task_input,"assignee_name",200,""),
                "created_by":user["id"],"team":_task_text(task_input,"team",80,"ai") or "ai",
                "priority":_task_text(task_input,"priority",30,"normal") or "normal",
                "due":_task_text(task_input,"due",10) or source_data.get("due",""),
                "status":"todo","type":"task","blocked":False,"points":None,"sprint":"",
                "pool_ref":source_id,"pool_source":source,"created":now,"updated":now}
        c.execute("INSERT INTO docs (path,parent,id,data,updated_by) VALUES (%s,%s,%s,%s,%s)",
                  (task_path,"tasks",task_id,Jsonb(data),user["id"]))
        if source=="pool":
            c.execute("DELETE FROM docs WHERE path=%s",(source_path,))
        else:
            updated_source={**source_data,"status":"taken","taken_by":assignee,
                            "taken_by_name":member[0] or assignee,"taken_at":now,"updated":now}
            if assignee!=user["id"]:
                updated_source["assigned_by"]=user["id"]
            c.execute("UPDATE docs SET data=%s,updated=now(),updated_by=%s WHERE path=%s",
                      (Jsonb(updated_source),user["id"],source_path))
        audit.record(c,user["id"],"task_claim" if assignee==user["id"] else "task_delegate",
                     task_path,audit.client_ip(request))
        audit.record(c,user["id"],"task_pool_consume",source_path,audit.client_ip(request))
    publish({"path":task_path,"parent":"tasks"})
    publish({"path":source_path,"parent":"market/data/"+("pool" if source=="pool" else "requests")})
    return {"ok":True,"id":task_id,"assignee":assignee}


@app.get("/api/events")
async def events(request: Request, user=Depends(current_user)):
    """Server-sent events: only {path, parent} of changed documents; clients refetch what they watch (so rules still apply)."""
    q: asyncio.Queue = asyncio.Queue()
    _subs.add(q)

    async def stream():
        try:
            yield "retry: 3000\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=20)
                    yield f"data: {msg}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
                if await request.is_disconnected():
                    break
        finally:
            _subs.discard(q)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ------------------------------------------------------------------ Claude scoring (optional)
_sample_hits: dict = {}


@app.get("/api/sample/status")
def sample_status(user=Depends(current_user)):
    return {"enabled": sample.enabled()}


@app.post("/api/sample")
async def sample_call(request: Request, user=Depends(current_user)):
    csrf(request)
    if not sample.enabled():
        raise HTTPException(404, "sample is not configured")
    now = time.time()
    hits = [t for t in _sample_hits.get(user["id"], []) if now - t < 60]
    if len(hits) >= 20:
        raise HTTPException(429, "too many requests")
    _sample_hits[user["id"]] = hits + [now]
    body = await request.json()
    tier = body.get("tier") if body.get("tier") in ("quick", "default", "complex") else "default"
    try:
        return await asyncio.to_thread(sample.complete, body.get("input"), tier)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception:
        raise HTTPException(502, "upstream error")


# ------------------------------------------------------------------ files
_uploads: dict = {}
MAX_UPLOADS_PER_HOUR = int(os.environ.get("MAX_UPLOADS_PER_HOUR", "100"))


@app.post("/api/assets")
async def upload(request: Request, file: UploadFile = File(...), user=Depends(current_user)):
    csrf(request)
    now = time.time()
    recent = [t for t in _uploads.get(user["id"], []) if now - t < 3600]
    if len(recent) >= MAX_UPLOADS_PER_HOUR:
        raise HTTPException(429, "too many uploads")
    _uploads[user["id"]] = recent + [now]
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "file too large")
    aid = secrets.token_hex(12)
    with db.pool().connection() as c:
        c.execute("INSERT INTO assets (id, name, mime, size, data, owner) VALUES (%s, %s, %s, %s, %s, %s)",
                  (aid, (file.filename or "")[:200], file.content_type or "application/octet-stream", len(data), data, user["id"]))
        audit.record(c, user["id"], "upload", aid, audit.client_ip(request))
    return {"id": aid}


@app.delete("/api/assets/{aid}")
def delete_asset(request: Request, aid: str, user=Depends(current_user)):
    csrf(request)
    if not re.fullmatch(r"[0-9a-f]{24}", aid):
        raise HTTPException(404)
    with db.pool().connection() as c:                                  # the owner, or whoever uploaded it
        row = c.execute("SELECT owner FROM assets WHERE id = %s", (aid,)).fetchone()
        if row is None:
            return {"ok": True}
        if user["role"] != "owner" and row[0] != user["id"]:
            raise HTTPException(403, "forbidden")
        c.execute("DELETE FROM assets WHERE id = %s", (aid,))
        audit.record(c, user["id"], "delete_asset", aid, audit.client_ip(request))
    return {"ok": True}


@app.get("/_blob/{aid}")
def blob(aid: str, user=Depends(current_user)):
    if not re.fullmatch(r"[0-9a-f]{24}", aid):
        raise HTTPException(404)
    with db.pool().connection() as c:
        row = c.execute("SELECT mime, data FROM assets WHERE id = %s", (aid,)).fetchone()
    if not row:
        raise HTTPException(404)
    # served as an attachment-safe type; never let an uploaded file run as HTML/JS in our origin
    mime = row[0] if row[0] and row[0].split(";")[0] in SAFE_MIME else "application/octet-stream"
    return Response(bytes(row[1]), media_type=mime, headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})


SAFE_MIME = {"image/png", "image/jpeg", "image/gif", "image/webp", "application/pdf", "text/plain", "application/json",
             "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/zip"}


# ------------------------------------------------------------------ external agents (bearer token, no cookies)
app.include_router(agents.router(publish))


# ------------------------------------------------------------------ pages
@app.get("/healthz")
def healthz():
    with db.pool().connection() as c:
        c.execute("SELECT 1")
    return {"ok": True}


@app.get("/data/{filename:path}")
def dashboard_data(filename: str, user=Depends(current_user)):
    """Serve only the JSON snapshots explicitly consumed by the dashboard, behind tab access."""
    module = DASHBOARD_DATA_ACCESS.get(filename.replace("\\\\", "/"))
    if module is None:
        raise HTTPException(404, "dashboard data not found")
    if user["role"] not in ("owner", "admin") and user["id"] not in user.get("tab_access", {}).get(module, []):
        raise HTTPException(403, "forbidden")
    rel = Path(filename)
    if rel.is_absolute() or ".." in rel.parts:
        raise HTTPException(404, "dashboard data not found")
    base = DATA_DIR.resolve()
    target = (base / rel).resolve()
    if base not in target.parents or not target.is_file():
        raise HTTPException(404, "dashboard data not found")
    return FileResponse(
        target,
        media_type="application/json",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if OPEN_ACCESS:
        return HTMLResponse(_picker_page(), headers={"Cache-Control": "no-store"})
    return (ROOT / "login.html").read_text(encoding="utf-8")


@app.get("/iPetro-User-Guide.pdf")
def user_guide():
    if not GUIDE_PDF.is_file():
        raise HTTPException(status_code=404, detail="guide missing")
    return FileResponse(GUIDE_PDF, media_type="application/pdf", filename="iPetro-User-Guide.pdf")


@app.get("/shim.js")
def shim():
    return Response((ROOT / "shim.js").read_text(encoding="utf-8"), media_type="application/javascript",
                    headers={"Cache-Control": "no-cache"})


def _dashboard():
    switch = ""
    if OPEN_ACCESS:
        switch = (
            "<script>document.addEventListener('DOMContentLoaded',function(){"
            "if(document.getElementById('switchUser'))return;"
            "var a=document.createElement('a');a.id='switchUser';a.href='/login';"
            "a.textContent='ورود اعضا';"
            "a.title='هر عضو نام خودش را انتخاب می‌کند';"
            "a.style.cssText='position:fixed;left:12px;bottom:12px;z-index:9999;background:#fff;"
            "border:1px solid #d9d3cf;border-radius:8px;padding:8px 12px;color:#1d1a19;"
            "text-decoration:none;font:14px Tahoma,sans-serif';"
            "document.body.appendChild(a);});</script>"
        )
    html = switch + '<script src="/shim.js"></script>' + PAGE.read_text(encoding="utf-8")
    return HTMLResponse(html, headers={"Cache-Control": "no-store", "X-Frame-Options": "SAMEORIGIN",
                                       "Referrer-Policy": "same-origin",
                                       "Permissions-Policy": "geolocation=(self)"})


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    if OPEN_ACCESS and not _session_user(request):
        return HTMLResponse(status_code=302, headers={"Location": "/login"})
    if not OPEN_ACCESS:
        try:
            current_user(request)
        except HTTPException:
            return HTMLResponse(status_code=302, headers={"Location": "/login"})
    return _dashboard()
