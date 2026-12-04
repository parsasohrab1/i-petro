"""Narrow API for external agents that update the dashboard (any tool that can send HTTPS requests).

An agent gets its own bearer token, never a person's password. The owner chooses which path prefixes the token may
read and write; private areas can never be granted; an agent cannot delete, cannot approve a task and cannot take
a task from its holder. See server/AGENTS_API.md.
"""
import json
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg.types.json import Jsonb

from . import audit, db, rules, security

TOKEN_PREFIX = "ipa_"
PRIVATE_ROOTS = {"finance", "clients", "scholarships", "members", "reports", "mindtest", "iqtest", "activity", "attendance",
                 "taskclaims"}
PRIVATE_SETTINGS = rules.ACCESS_DOCS | {"scholar"}
PER_MINUTE = 120
_hits: dict = {}
_bad: dict = {}


def private(segs) -> bool:
    return segs[0] in PRIVATE_ROOTS or (segs[0] == "settings" and len(segs) > 1 and segs[1] in PRIVATE_SETTINGS)


def covered(path: str, prefixes) -> bool:
    """True when `path` lies under one of the granted prefixes (whole segments) and is not a private area."""
    segs = rules.split(path)
    if private(segs):
        return False
    return any(segs[:len(p)] == p for p in (rules.split(x) for x in prefixes))


def grantable(prefix: str) -> bool:
    segs = rules.split(prefix)
    return not private(segs) and segs != ["settings"]                # settings only one document at a time


def task_change_allowed(old, new) -> bool:
    if new.get("status") == "approved" and (old or {}).get("status") != "approved":
        return False                                                  # approval is a human decision
    if old is None:
        return True
    if old.get("status") == "approved":
        return False
    return all(new.get(k) == old.get(k) for k in ("assignee", "created_by") if old.get(k))


def current_agent(request: Request):
    ip = audit.client_ip(request)
    now = time.time()
    bad = [t for t in _bad.get(ip, []) if now - t < 600]
    if len(bad) >= 20:
        raise HTTPException(429, "too many attempts")
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    row = None
    if scheme.lower() == "bearer" and token.startswith(TOKEN_PREFIX):
        with db.pool().connection() as c:
            row = c.execute("SELECT name, read_paths, write_paths FROM agent_tokens "
                            "WHERE token_hash = %s AND NOT revoked AND expires > now()",
                            (security.token_hash(token),)).fetchone()
    if not row:
        _bad[ip] = bad + [now]
        raise HTTPException(401, "invalid agent token")
    hits = [t for t in _hits.get(row[0], []) if now - t < 60]
    if len(hits) >= PER_MINUTE:
        raise HTTPException(429, "too many requests")
    _hits[row[0]] = hits + [now]
    return {"name": row[0], "read": row[1], "write": row[2]}


def _check(path: str, want_doc: bool, prefixes):
    try:
        if rules.is_doc(path) != want_doc:
            raise ValueError
        path = path.strip("/")
        allowed = covered(path, prefixes)
    except ValueError:
        raise HTTPException(400, "bad path")
    if not allowed:
        raise HTTPException(403, "this token does not cover that path")
    return path


def router(publish):
    r = APIRouter(prefix="/api/agent")

    @r.get("/me")
    def me(agent=Depends(current_agent)):
        return agent

    @r.get("/doc")
    def get_doc(path: str, agent=Depends(current_agent)):
        path = _check(path, True, agent["read"])
        with db.pool().connection() as c:
            row = c.execute("SELECT data FROM docs WHERE path = %s", (path,)).fetchone()
        return {"exists": True, "data": row[0]} if row else {"exists": False}

    @r.get("/col")
    def get_col(path: str, agent=Depends(current_agent)):
        path = _check(path, False, agent["read"])
        with db.pool().connection() as c:
            rows = c.execute("SELECT id, data FROM docs WHERE parent = %s ORDER BY id", (path,)).fetchall()
        return {"docs": [{"id": i, "data": d} for i, d in rows if covered(f"{path}/{i}", agent["read"])]}

    @r.patch("/doc")
    async def patch_doc(request: Request, path: str, agent=Depends(current_agent)):
        """Merges the sent fields into the document (creates it if missing); other fields stay as they are."""
        path = _check(path, True, agent["write"])
        raw = await request.body()
        if len(raw) > rules.MAX_DOC_BYTES:
            raise HTTPException(413, "document too large")
        try:
            fields = json.loads(raw)
            assert isinstance(fields, dict) and fields
        except Exception:
            raise HTTPException(400, "body must be a non-empty JSON object")
        who = "agent:" + agent["name"]
        with db.pool().connection() as c:
            old = c.execute("SELECT data FROM docs WHERE path = %s FOR UPDATE", (path,)).fetchone()
            old = old[0] if old else None
            new = {**(old or {}), **fields}
            if rules.split(path)[0] == "tasks" and not task_change_allowed(old, new):
                raise HTTPException(403, "agents cannot approve tasks or change who holds them")
            if len(json.dumps(new).encode()) > rules.MAX_DOC_BYTES:
                raise HTTPException(413, "document too large")
            c.execute("INSERT INTO docs (path, parent, id, data, updated_by) VALUES (%s, %s, %s, %s, %s) "
                      "ON CONFLICT (path) DO UPDATE SET data = EXCLUDED.data, updated = now(), updated_by = EXCLUDED.updated_by",
                      (path, rules.parent_of(path), path.split("/")[-1], Jsonb(new), who))
            # the previous values of the changed fields, so a bad agent edit can be put back
            audit.record(c, who, "agent_write",
                         path + " " + json.dumps({k: (old or {}).get(k) for k in fields}, ensure_ascii=False)[:4000],
                         audit.client_ip(request))
        publish({"path": path, "parent": rules.parent_of(path)})
        return {"ok": True}

    return r
