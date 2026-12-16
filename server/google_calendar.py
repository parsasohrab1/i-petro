"""Per-member Google Calendar OAuth and BPMS task event sync."""
import json
import os
from datetime import date, timedelta

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from . import audit, db, security

SCOPES = ["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/calendar.events"]
DEFAULT_REDIRECT = "http://localhost:8088/api/integrations/google-calendar/callback"


def _config():
    client_id = os.getenv("GOOGLE_CALENDAR_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("GOOGLE_CALENDAR_REDIRECT_URI", DEFAULT_REDIRECT).strip()
    if not client_id or not client_secret:
        raise HTTPException(503, "Google Calendar OAuth is not configured")
    return {"web": {"client_id": client_id, "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri]}}, redirect_uri


def _cipher():
    key = os.getenv("GOOGLE_CALENDAR_TOKEN_ENCRYPTION_KEY", "").strip()
    if not key:
        raise HTTPException(503, "Google Calendar token encryption key is not configured")
    try:
        return Fernet(key.encode("ascii"))
    except Exception as exc:
        raise HTTPException(503, "Google Calendar token encryption key is invalid") from exc


def _flow(state=None):
    config, redirect_uri = _config()
    flow = Flow.from_client_config(config, scopes=SCOPES, state=state)
    flow.redirect_uri = redirect_uri
    return flow


def router(current_user, csrf):
    api = APIRouter()

    @api.get("/api/integrations/google-calendar/status")
    def status(user=Depends(current_user)):
        with db.pool().connection() as c:
            row = c.execute("SELECT google_email, connected_at FROM google_calendar_tokens WHERE user_id=%s",
                            (user["id"],)).fetchone()
        return {"configured": bool(os.getenv("GOOGLE_CALENDAR_CLIENT_ID") and os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET")),
                "connected": bool(row), "google_email": row[0] if row else None,
                "connected_at": row[1].isoformat() if row and row[1] else None,
                "redirect_uri": os.getenv("GOOGLE_CALENDAR_REDIRECT_URI", DEFAULT_REDIRECT)}

    @api.get("/api/integrations/google-calendar/connect")
    def connect(request: Request, user=Depends(current_user)):
        flow = _flow()
        authorization_url, state = flow.authorization_url(
            access_type="offline", include_granted_scopes="true", prompt="consent")
        session = request.cookies.get("ppt_session")
        if not session:
            raise HTTPException(401, "login required")
        with db.pool().connection() as c:
            c.execute("DELETE FROM google_calendar_oauth_states WHERE expires_at < now()")
            c.execute("INSERT INTO google_calendar_oauth_states(state,user_id,session_hash,expires_at) "
                      "VALUES (%s,%s,%s,now()+interval '10 minutes')",
                      (state, user["id"], security.token_hash(session)))
        return RedirectResponse(authorization_url, status_code=302)

    @api.get("/api/integrations/google-calendar/callback")
    def callback(request: Request):
        state, code = request.query_params.get("state", ""), request.query_params.get("code", "")
        session = request.cookies.get("ppt_session")
        if not state or not code or not session:
            raise HTTPException(400, "OAuth callback is missing state, code, or session")
        with db.pool().connection() as c:
            row = c.execute("DELETE FROM google_calendar_oauth_states WHERE state=%s AND session_hash=%s "
                            "AND expires_at>now() RETURNING user_id",
                            (state, security.token_hash(session))).fetchone()
        if not row:
            raise HTTPException(400, "OAuth state is invalid, expired, or belongs to another session")
        flow = _flow(state=state)
        try:
            flow.fetch_token(code=code)
            credentials = flow.credentials
            profile = build("oauth2", "v2", credentials=credentials, cache_discovery=False).userinfo().get().execute()
            google_email = str(profile.get("email") or "")[:320]
            if not google_email:
                raise ValueError("Google account email was not returned")
            encrypted = _cipher().encrypt(credentials.to_json().encode("utf-8"))
        except Exception as exc:
            raise HTTPException(502, "Google authorization could not be completed") from exc
        with db.pool().connection() as c:
            c.execute("INSERT INTO google_calendar_tokens(user_id,google_email,credentials_enc,connected_at) "
                      "VALUES (%s,%s,%s,now()) ON CONFLICT(user_id) DO UPDATE SET "
                      "google_email=EXCLUDED.google_email,credentials_enc=EXCLUDED.credentials_enc,connected_at=now()",
                      (row[0], google_email, encrypted))
        return RedirectResponse("/?google_calendar=connected", status_code=303)

    @api.post("/api/integrations/google-calendar/disconnect")
    def disconnect(request: Request, user=Depends(current_user)):
        csrf(request)
        with db.pool().connection() as c:
            c.execute("DELETE FROM google_calendar_tokens WHERE user_id=%s", (user["id"],))
            c.execute("DELETE FROM google_calendar_events WHERE owner_id=%s", (user["id"],))
            audit.record(c, user["id"], "google_calendar_disconnect", None, audit.client_ip(request))
        return {"ok": True}

    @api.post("/api/integrations/google-calendar/sync-task/{task_id}")
    def sync_task(task_id: str, request: Request, user=Depends(current_user)):
        csrf(request)
        if not task_id or len(task_id) > 180 or "/" in task_id:
            raise HTTPException(400, "invalid task id")
        with db.pool().connection() as c:
            task_row = c.execute("SELECT data FROM docs WHERE path=%s", ("tasks/" + task_id,)).fetchone()
            if not task_row:
                raise HTTPException(404, "task not found")
            task = task_row[0] or {}
            if task.get("assignee") != user["id"]:
                raise HTTPException(403, "only the assigned member can sync this task")
            token_row = c.execute("SELECT credentials_enc FROM google_calendar_tokens WHERE user_id=%s",
                                  (user["id"],)).fetchone()
            if not token_row:
                raise HTTPException(409, "connect your Google Calendar account first")
            event_row = c.execute("SELECT event_id FROM google_calendar_events WHERE task_id=%s AND owner_id=%s",
                                  (task_id, user["id"])).fetchone()
        try:
            token_json = _cipher().decrypt(bytes(token_row[0])).decode("utf-8")
            from google.oauth2.credentials import Credentials
            credentials = Credentials.from_authorized_user_info(json.loads(token_json), SCOPES)
            service = build("calendar", "v3", credentials=credentials, cache_discovery=False)
            status_value = str(task.get("status") or "todo").lower()
            if status_value in {"completed", "done", "closed", "cancelled", "canceled"}:
                if event_row:
                    try:
                        service.events().delete(calendarId="primary", eventId=event_row[0]).execute()
                    except HttpError as exc:
                        if getattr(exc, "status_code", None) != 404:
                            raise
                    with db.pool().connection() as c:
                        c.execute("DELETE FROM google_calendar_events WHERE task_id=%s AND owner_id=%s",
                                  (task_id, user["id"]))
                return {"ok": True, "action": "deleted" if event_row else "no_active_event"}
            try:
                due = date.fromisoformat(str(task.get("due") or "")[:10])
            except ValueError:
                raise HTTPException(422, "task needs a valid due date before it can be added to Calendar")
            body = {"summary": str(task.get("title") or "iPetro task")[:500],
                    "description": ("iPetro task ID: " + task_id + "\n" +
                                    str(task.get("desc") or "")[:4000] +
                                    "\n\nOpen iPetro to view the current task details."),
                    "start": {"date": due.isoformat()},
                    "end": {"date": (due + timedelta(days=1)).isoformat()},
                    "extendedProperties": {"private": {"ipetro_task_id": task_id}}}
            if event_row:
                event = service.events().update(calendarId="primary", eventId=event_row[0], body=body).execute()
                action = "updated"
            else:
                event = service.events().insert(calendarId="primary", body=body).execute()
                action = "created"
            with db.pool().connection() as c:
                c.execute("INSERT INTO google_calendar_events(task_id,owner_id,event_id,updated_at) "
                          "VALUES (%s,%s,%s,now()) ON CONFLICT(task_id) DO UPDATE SET "
                          "owner_id=EXCLUDED.owner_id,event_id=EXCLUDED.event_id,updated_at=now()",
                          (task_id, user["id"], event["id"]))
            return {"ok": True, "action": action, "event_id": event["id"], "html_link": event.get("htmlLink")}
        except HTTPException:
            raise
        except InvalidToken as exc:
            raise HTTPException(503, "Calendar token encryption key changed or stored token is unreadable") from exc
        except Exception as exc:
            raise HTTPException(502, "Google Calendar synchronization failed") from exc

    @api.post("/api/integrations/google-calendar/sync-my-tasks")
    def sync_my_tasks(request: Request, user=Depends(current_user)):
        csrf(request)
        with db.pool().connection() as c:
            rows = c.execute(
                "SELECT id FROM docs WHERE parent='tasks' AND data->>'assignee'=%s ORDER BY id",
                (user["id"],),
            ).fetchall()
        results = {"created": 0, "updated": 0, "deleted": 0, "skipped": 0, "failed": 0}
        for (task_id,) in rows:
            try:
                result = sync_task(str(task_id), request, user)
                action = result.get("action", "skipped")
                if action in results:
                    results[action] += 1
                else:
                    results["skipped"] += 1
            except HTTPException as exc:
                if exc.status_code == 422:
                    results["skipped"] += 1
                else:
                    results["failed"] += 1
        return {"ok": results["failed"] == 0, "total": len(rows), "results": results}

    return api
