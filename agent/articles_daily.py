"""Daily tracker for rejected / remediated articles.

Source of truth (shared with the Article status audit worker — do not fork):
  ARTICLES.md
  data/articles_worklist.json
  data/articles_email_status.json
  data/articles_registration_status.json
  data/articles_reject_audit.json
  data/articles_reject_reason_map.json
  data/articles_reject_remediation_policy.json
  data/articles_repo.json

Hard ownership while the audit PR is open (see docs/state.md):
  The tracker MUST NOT write:
    data/articles_email_status.json
    data/articles_registration_status.json
    data/articles_worklist.json
    ARTICLES.md (latest mirror paragraph)
  Gmail deltas go to data/articles_tracker_gmail_overlay.json.
  Revival jobs go to data/articles_remediation_queue.json / revival queue input.

Gmail policy:
  No fixed historical window (never “since 9 Dec” only).
  For each known manuscript id / title, search the FULL mailbox history;
  daily runs only append messages newer than the per-reg watermark.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Optional

from . import articles_credentials as creds
from . import articles_remediate as remediate
from .config import DATA_DIR, ROOT

WORKLIST = DATA_DIR / "articles_worklist.json"
EMAIL_STATUS = DATA_DIR / "articles_email_status.json"
REG_STATUS = DATA_DIR / "articles_registration_status.json"
REJECT_AUDIT = DATA_DIR / "articles_reject_audit.json"
REASON_MAP = DATA_DIR / "articles_reject_reason_map.json"
DAILY_STATE = DATA_DIR / "articles_daily_state.json"
DAILY_REPORT = DATA_DIR / "articles_daily_report.json"
GOOGLE_SHEET = DATA_DIR / "articles_google_sheet.json"
FORCE_QUEUE = DATA_DIR / "articles_tracker_force_queue.json"
GMAIL_OVERLAY = DATA_DIR / "articles_tracker_gmail_overlay.json"
REVIVAL_QUEUE = DATA_DIR / "articles_tracker_revival_queue.json"
# Produced by Article status audit worker (PR #116); preferred revival input.
AUDIT_REVIVE_QUEUE = DATA_DIR / "articles_revive_queue.json"
ARTICLES_MD = ROOT / "ARTICLES.md"

# Owned by Article status audit worker until its PR lands — never rewrite from this module.
AUDIT_OWNED_PATHS = frozenset({
    WORKLIST.resolve(),
    EMAIL_STATUS.resolve(),
    REG_STATUS.resolve(),
    ARTICLES_MD.resolve(),
})

GMAIL_ACCOUNT = "oil.ms.sohrabi@gmail.com"
AUDIT_BRANCH_DEFAULT = "cursor/articles-status-audit-dec12-3507"

BUCKET_FROM_STAGE = {
    "reject": "todo",
    "rejected": "todo",
    "fixing": "todo",
    "author_corrections": "doing",
    "transfer": "doing",
    "revision": "doing",
    "review": "done",
    "under_review": "done",
    "submitted": "done",
    "registered": "done",
}


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")


def _load(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: Any) -> None:
    """Persist JSON unless the path is audit-owned (raises if attempted)."""
    if path.resolve() in AUDIT_OWNED_PATHS:
        raise PermissionError(
            f"Refusing to write audit-owned path {path}. "
            f"Status content is owned by {AUDIT_BRANCH_DEFAULT} until that PR lands."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")


def load_google_sheet_config() -> dict:
    """Canonical Google Sheet mirror of exports/articles/latest.xlsx (overwrite in place)."""
    cfg = _load(
        GOOGLE_SHEET,
        {
            "title": "iPetro Articles Registry (daily)",
            "url": None,
            "spreadsheet_id": None,
            "sheets": ["خلاصه", "رجیستری مقالات"],
            "sync_mode": "browser_overwrite_in_place",
            "note": "URL filled after first Drive upload; daily Automation overwrites same spreadsheet.",
        },
    )
    return cfg


def status_count_deltas(previous: dict, current: dict) -> dict[str, int]:
    """Δ of Persian status counts vs the previous daily report's excel_registry."""
    prev = ((previous or {}).get("excel_registry") or {}).get("status_counts") or {}
    cur = (current or {}) if isinstance(current, dict) else {}
    keys = sorted(set(prev) | set(cur))
    return {k: int(cur.get(k, 0)) - int(prev.get(k, 0)) for k in keys}


def build_full_daily_summary(
    report: dict,
    *,
    previous_report: Optional[dict] = None,
    google_sheet: Optional[dict] = None,
) -> dict:
    """Concise full daily report block for PR body / iPetro / Automation summary."""
    excel = report.get("excel_registry") or {}
    corr = (excel.get("correction_tasks") if excel else None) or report.get("correction_tasks") or {}
    prev = previous_report or _load(DAILY_REPORT, {})
    prev_corr = ((prev.get("excel_registry") or {}).get("correction_tasks") or {})
    status_counts = excel.get("status_counts") or {}
    mutate = report.get("mutate_actions_awaiting_user_confirm") or []
    blocker = report.get("portal_login_blocker") or {}
    sheet = google_sheet if google_sheet is not None else load_google_sheet_config()
    user_input: list[str] = []
    if blocker.get("need"):
        user_input.append(f"portal_login: {blocker.get('need')}")
    for m in mutate[:30]:
        user_input.append(
            f"mutate_confirm: {m.get('article') or m.get('id')} — {m.get('action')} ({m.get('reg')})"
        )
    if report.get("credential_requests_open"):
        user_input.append(f"credential_requests_open={report.get('credential_requests_open')}")
    asce = [
        s for s in (blocker.get("sites") or [])
        if "asce" in str(s).lower() or "jrnwreng" in str(s).lower()
    ]
    if asce:
        user_input.append("ASCE/JRNWRENG password still pending (never store in git)")
    return {
        "updated": report.get("updated") or _now(),
        "status_counts": status_counts,
        "status_count_deltas_vs_previous": status_count_deltas(prev, status_counts),
        "excel_path": excel.get("latest_xlsx") or "exports/articles/latest.xlsx",
        "google_sheet": {
            "title": sheet.get("title"),
            "url": sheet.get("url"),
            "spreadsheet_id": sheet.get("spreadsheet_id"),
            "sync_mode": sheet.get("sync_mode") or "browser_overwrite_in_place",
        },
        "correction_tasks": {
            "open": corr.get("open", 0),
            "closed": corr.get("closed", 0),
            "created_this_run": corr.get("created_this_run", 0),
            "closed_this_run": corr.get("closed_this_run", 0),
            "created_by_performer": corr.get("created_by_performer") or {},
            "closed_by_performer": corr.get("closed_by_performer") or {},
            "previous_open": prev_corr.get("open"),
        },
        "needs_user_input": user_input,
        "gmail_new_messages": report.get("gmail_new_messages", 0),
        "portal_action_ids": report.get("portal_action_ids") or [],
        "audit_lock": report.get("audit_lock"),
    }


def load_sources() -> dict:
    return {
        "worklist": _load(WORKLIST, {"queue": []}),
        "email_status": _load(EMAIL_STATUS, {"email": GMAIL_ACCOUNT, "evidence": []}),
        "registration": _load(REG_STATUS, {"registered": []}),
        "reject_audit": _load(REJECT_AUDIT, {"ready": []}),
        "reason_map": _load(REASON_MAP, {"items": []}),
        "daily_state": _load(DAILY_STATE, {"credential_requests": [], "portal_lock": {}, "gmail_watermarks": {}}),
        "force_queue": _load(FORCE_QUEUE, {"items": [], "registered_noted_for_audit": []}),
        "gmail_overlay": _load(GMAIL_OVERLAY, {"email": GMAIL_ACCOUNT, "evidence": [], "messages": []}),
        "revival_queue": _load(REVIVAL_QUEUE, {"items": []}),
        "audit_revive": _load(AUDIT_REVIVE_QUEUE, {"revive_queue": [], "mutate_actions_awaiting_user_confirm": [], "portal_login_blocker": {}}),
    }


# Monitor-only audit paths — track in report, do not open TRL5/journal remediation jobs.
MONITOR_REVIVE_PATHS = frozenset({
    "none_monitor",
    "none_monitor_plus_decline_apen_transfer",
})
# Portal mutations / user decisions — await confirm; not automatic TRL5 packs.
PORTAL_ACTION_REVIVE_PATHS = frozenset({
    "complete_portal_then_monitor",
    "user_decision_complete_or_abandon_transfer",
    "portal_cleanup",
})

# Coordinator focus set from #116 (active revive / portal work).
REVIVE_FOCUS_IDS = frozenset({
    "controltune",
    "gridguard",
    "ipind",
    "npp-hmi",
    "damops",
    "leakgraph-envsoft",
    "omicsguard",
    "barekat-crmethods",
    "hqca-jmgm",
    "loadrecal-ijepes",
    "fuel-incomplete-duplicate",
    "jimh-batch",
})


def normalize_audit_revive_items(audit_revive: dict) -> list[dict]:
    """Map audit worker revive_queue rows into tracker items (no status-file writes).

    Returns all rows with track_mode in {revive, portal_action, monitor}.
    Only `revive` rows feed remediation jobs (force_trl5).
    """
    out = []
    for row in audit_revive.get("revive_queue") or []:
        path = (row.get("revive_path") or "").strip().lower()
        if (
            path in MONITOR_REVIVE_PATHS
            or path.startswith("none_monitor")
            or path.startswith("merged_into_")
        ):
            track_mode = "monitor"
            kind_hint = "monitor"
            force = False
        elif path in PORTAL_ACTION_REVIVE_PATHS:
            track_mode = "portal_action"
            kind_hint = path
            force = False
        elif "technical" in path and "change_journal" in path:
            # technical_upgrade_then_change_journal / change_journal_plus_technical_upgrade
            track_mode = "revive"
            kind_hint = "journal_change"
            force = True
        elif path.startswith("change_journal") or "change_journal" in path:
            track_mode = "revive"
            kind_hint = "journal_change"
            force = True
        elif "technical_upgrade" in path or "cleanup_then_technical" in path:
            track_mode = "revive"
            kind_hint = "scientific_upgrade_trl5"
            force = True
        else:
            track_mode = "revive"
            kind_hint = "scientific_upgrade_trl5"
            force = True
        out.append({
            "id": row.get("id"),
            "reg": row.get("reg") or row.get("id"),
            "product": row.get("product") or row.get("pack") or row.get("id"),
            "product_folder": row.get("product") or row.get("pack"),
            "reject_reason": row.get("reject_reason") or "",
            "suggested_journal": row.get("suggested_journal") or "",
            "host": row.get("suggested_journal") or "",
            "portal": row.get("portal"),
            "status": row.get("final_status") or "rejected_needs_remediation",
            "action": path or "scientific_upgrade",
            "revival_path": kind_hint,
            "audit_revive_path": path,
            "track_mode": track_mode,
            "technical_notes": row.get("technical_notes") or "",
            "user_must": row.get("user_must") or "",
            "title": row.get("title") or "",
            "force_trl5": force,
            "source": "articles_revive_queue.json",
        })
    return out


def active_revive_force_items(audit_items: list[dict]) -> list[dict]:
    """Only revive-mode rows become remediation force items."""
    return [i for i in audit_items if i.get("track_mode") == "revive" and i.get("force_trl5")]


def merge_email_evidence(email_status: dict, overlay: dict) -> dict:
    """Read-only merge: audit-owned email_status + tracker overlay (overlay wins per reg)."""
    evidence = list(email_status.get("evidence") or [])
    by_reg = {e.get("reg"): i for i, e in enumerate(evidence) if e.get("reg")}
    for row in overlay.get("evidence") or []:
        reg = row.get("reg")
        if not reg:
            continue
        if reg in by_reg:
            evidence[by_reg[reg]] = {**evidence[by_reg[reg]], **row}
        else:
            evidence.append(row)
            by_reg[reg] = len(evidence) - 1
    out = dict(email_status)
    out["evidence"] = evidence
    return out


def gmail_query_for_reg(reg: str) -> str:
    """Full-history Gmail query for one manuscript id — no newer_than / after: window."""
    reg = (reg or "").strip()
    if not reg:
        return ""
    # Quoting keeps hyphenated IDs intact; no date operator by design.
    return f'subject:"{reg}" OR "{reg}"'


def gmail_queries_for_articles(regs: list[str]) -> list[dict]:
    """Build per-article full-history queries for Cursor Automation / Gmail MCP."""
    out = []
    for reg in regs:
        q = gmail_query_for_reg(reg)
        if q:
            out.append({"reg": reg, "query": q, "window": "full_history"})
    return out


def known_regs(sources: dict) -> list[str]:
    regs = set()
    for e in (sources["email_status"].get("evidence") or []):
        if e.get("reg"):
            regs.add(e["reg"])
    for e in (sources["gmail_overlay"].get("evidence") or []):
        if e.get("reg"):
            regs.add(e["reg"])
    for row in (sources["registration"].get("registered") or []):
        if row.get("id"):
            regs.add(row["id"])
    for item in (sources["worklist"].get("queue") or []):
        if item.get("reg"):
            regs.add(item["reg"])
    for item in (sources["force_queue"].get("items") or []):
        if item.get("reg"):
            regs.add(item["reg"])
    for item in (sources["revival_queue"].get("items") or []):
        if item.get("reg"):
            regs.add(item["reg"])
    for item in normalize_audit_revive_items(sources.get("audit_revive") or {}):
        if item.get("reg"):
            regs.add(str(item["reg"]))
    for item in (sources["reason_map"].get("items") or []):
        reg = item.get("reg")
        if reg and reg not in {"—", "-", "n/a", "N/A"}:
            regs.add(reg)
    return sorted(regs)


def ingest_gmail_export(export_path: Path, overlay: dict, watermarks: dict) -> tuple[dict, dict, int]:
    """Merge a Gmail export into the tracker overlay only (never audit-owned email_status).

    Accepts either:
      {"messages":[...]} / bare list  — full or incremental dump
      {"by_reg": {"EGYR-…": [messages…]}}

    Incremental rule: skip message ids already seen; update per-reg watermark to newest
    message date/id. There is NO fixed calendar lower bound.
    """
    raw = json.loads(export_path.read_text(encoding="utf-8"))
    messages: list[dict] = []
    if isinstance(raw, list):
        messages = raw
    elif isinstance(raw, dict):
        if isinstance(raw.get("messages"), list):
            messages = raw["messages"]
        elif isinstance(raw.get("by_reg"), dict):
            for reg, msgs in raw["by_reg"].items():
                for m in msgs or []:
                    messages.append({**m, "reg": m.get("reg") or reg})

    seen_list = [str(x) for x in (overlay.get("seen_message_ids") or []) if x]
    seen_ids = set(seen_list)
    evidence = list(overlay.get("evidence") or [])
    by_reg = {e.get("reg"): i for i, e in enumerate(evidence) if e.get("reg")}
    history = list(overlay.get("messages") or [])
    added = 0

    for msg in messages:
        reg = msg.get("reg") or _guess_reg(msg.get("subject") or "", msg.get("snippet") or "", msg.get("body") or "")
        if not reg:
            continue
        mid = str(msg.get("id") or msg.get("message_id") or "")
        if not mid:
            # Stable synthetic id so id-less rows still dedupe across runs.
            mid = "syn-" + hashlib.sha1(
                f"{reg}|{msg.get('subject') or ''}|{msg.get('date') or ''}|{(msg.get('snippet') or '')[:120]}".encode()
            ).hexdigest()[:20]
        if mid in seen_ids:
            continue
        msg_dt = _parse_msg_datetime(msg)
        wm = watermarks.get(reg) or {}
        wm_dt = _parse_msg_datetime({"date": wm.get("date")}) if wm.get("date") else None
        # Drop mail strictly older than the per-reg watermark (already ingested earlier).
        if msg_dt and wm_dt and msg_dt < wm_dt:
            seen_list.append(mid)
            seen_ids.add(mid)
            continue
        stage, bucket, note = classify_email(msg)
        reject_reason = extract_reject_reason(msg) if stage == "rejected" else (msg.get("reject_reason") or "")
        row = {
            "reg": reg,
            "subject": (msg.get("subject") or "")[:200],
            "bucket": bucket,
            "stage": stage,
            "from": _short_from(msg.get("from") or ""),
            "date": _msg_date(msg),
            "note": note,
            "reject_reason": reject_reason,
            "source": "gmail_export_overlay",
            "message_id": mid,
            "updated": _now(),
        }
        if reg in by_reg:
            prev = evidence[by_reg[reg]]
            # Prefer newer dated row; keep reject_reason if new one empty
            if _date_key(row["date"]) >= _date_key(prev.get("date")):
                merged = {**prev, **row}
                if not merged.get("reject_reason"):
                    merged["reject_reason"] = prev.get("reject_reason") or ""
                evidence[by_reg[reg]] = merged
            else:
                if reject_reason and not prev.get("reject_reason"):
                    evidence[by_reg[reg]]["reject_reason"] = reject_reason
        else:
            evidence.append(row)
            by_reg[reg] = len(evidence) - 1
        history.append({k: row[k] for k in row if k != "note"} | {"subject": row["subject"]})
        seen_list.append(mid)
        seen_ids.add(mid)
        if _date_key(row["date"]) >= _date_key(wm.get("date")):
            watermarks[reg] = {
                "date": row["date"],
                "message_id": mid or wm.get("message_id"),
                "updated": _now(),
            }
        added += 1

    overlay["evidence"] = evidence
    overlay["messages"] = history[-5000:]  # retain long tail; not a search window
    # Insertion-order trim (not lexicographic) so recent ids are kept.
    overlay["seen_message_ids"] = seen_list[-20000:]
    overlay["email"] = overlay.get("email") or GMAIL_ACCOUNT
    overlay["updated"] = _now()
    overlay["history_policy"] = "full_mailbox_per_reg_no_fixed_window"
    overlay["note"] = (
        "Tracker overlay only. Canonical portal-mail mirror remains data/articles_email_status.json "
        f"(owned by audit branch {AUDIT_BRANCH_DEFAULT} until its PR lands)."
    )
    return overlay, watermarks, added


def _parse_msg_datetime(msg: dict) -> Optional[datetime]:
    """Parse Gmail/export date into an aware UTC datetime (or None)."""
    raw = msg.get("date") if msg else None
    if raw is None or raw == "":
        internal = msg.get("internalDate") if msg else None
        if internal is None or internal == "":
            return None
        try:
            n = float(internal)
            if n > 1e12:  # ms
                n /= 1000.0
            return datetime.fromtimestamp(n, tz=timezone.utc)
        except (TypeError, ValueError, OSError, OverflowError):
            return None
    if isinstance(raw, (int, float)):
        try:
            n = float(raw)
            if n > 1e12:
                n /= 1000.0
            return datetime.fromtimestamp(n, tz=timezone.utc)
        except (TypeError, ValueError, OSError, OverflowError):
            return None
    text = str(raw).strip()
    if not text:
        return None
    # ISO / YYYY-MM-DD first (avoid weekday-name RFC false positives on [:10])
    if re.match(r"^\d{4}-\d{2}-\d{2}", text):
        try:
            iso = text.replace("Z", "+00:00")
            dt = datetime.fromisoformat(iso)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            try:
                return datetime.strptime(text[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                pass
    try:
        dt = parsedate_to_datetime(text)
        if dt is None:
            return None
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


def _msg_date(msg: dict) -> str:
    dt = _parse_msg_datetime(msg)
    if dt:
        return dt.astimezone(timezone.utc).date().isoformat()
    return ""


def _date_key(value: Optional[str]) -> str:
    """Sortable UTC date key; empty sorts as oldest."""
    if not value:
        return ""
    dt = _parse_msg_datetime({"date": value})
    if dt:
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Last resort: ISO date prefix only when already YYYY-MM-DD
    if re.match(r"^\d{4}-\d{2}-\d{2}", value):
        return value[:10]
    return ""


_REG_RE = re.compile(
    r"\b("
    r"[A-Z]{2,12}-[A-Z]?-?\d{2}-\d{4,6}"
    r"|[A-Z]{3,12}\d{5,8}"
    r"|[a-z]{2,12}-\d{4}-\d{5,7}"
    r")\b"
)


def _guess_reg(*parts: str) -> Optional[str]:
    blob = " ".join(parts)
    m = _REG_RE.search(blob)
    return m.group(1) if m else None


def _short_from(value: str) -> str:
    value = value.lower()
    for host in ("editorialmanager.com", "manuscriptcentral.com", "elsevier.com",
                 "mdpi.com", "springernature.com", "ieee.org"):
        if host in value:
            return host
    return value[:80]


def classify_email(msg: dict) -> tuple[str, str, str]:
    subject = (msg.get("subject") or "").lower()
    body = ((msg.get("snippet") or "") + " " + (msg.get("body") or "")).lower()
    blob = subject + " " + body
    note = ""
    if "reject" in blob or "declined" in blob or "not accept" in blob or "not suitable" in blob:
        return "rejected", "todo", "Decision: rejected (from email)."
    if "out of scope" in blob or "does not fit" in blob or "outside the scope" in blob:
        return "rejected", "todo", "Decision: rejected / out of scope (from email)."
    if "author attention" in blob or "unsubmitted" in blob or "requires action" in blob or "corrections" in blob:
        return "author_corrections", "doing", "Author action required."
    if "transfer" in blob:
        return "transfer", "doing", "Transfer in progress; complete only with user approval."
    if "pdf" in blob and ("approv" in blob or "require" in blob):
        return "pdf_approval_needed", "doing", "PDF approval needed — human only."
    if "confirming your submission" in blob or "acknowledgement of receipt" in blob or "manuscript submission" in blob:
        return "review", "done", "Submission receipt."
    if "decision" in blob and "accept" in blob:
        return "accepted", "done", "Acceptance decision."
    if msg.get("stage"):
        stage = msg["stage"]
        return stage, BUCKET_FROM_STAGE.get(stage, "doing"), note
    return "unknown", "doing", "Unclassified portal mail; review manually."


def extract_reject_reason(msg: dict) -> str:
    """Pull a short reject rationale from subject/snippet/body when present."""
    if msg.get("reject_reason"):
        return str(msg["reject_reason"]).strip()
    blob = " ".join([
        msg.get("subject") or "",
        msg.get("snippet") or "",
        (msg.get("body") or "")[:4000],
    ])
    # Common Elsevier / journal phrasings
    patterns = [
        r"(?:reason(?:s)? for (?:this )?decision[:\s]+)(.{40,400}?)(?:\n\n|\r\n\r\n|$)",
        r"(?:we regret .{0,80}?because[:\s]+)(.{40,400}?)(?:\n\n|$)",
        r"(?:not been accepted .{0,80}?[:\s]+)(.{40,400}?)(?:\n\n|$)",
        r"(?:out of scope|does not fit|insufficient novelty|originality|overlap)(.{0,300})",
    ]
    for pat in patterns:
        m = re.search(pat, blob, flags=re.I | re.S)
        if m:
            text = (m.group(0) if m.lastindex is None else m.group(0)).strip()
            return re.sub(r"\s+", " ", text)[:500]
    # Fall back to snippet
    snip = (msg.get("snippet") or "").strip()
    return snip[:500] if snip else ""


def reconcile(sources: dict) -> dict:
    """Build a unified view from SoT JSON (read-only) + overlay."""
    worklist = sources["worklist"]
    merged_email = merge_email_evidence(sources["email_status"], sources["gmail_overlay"])
    email = {e.get("reg"): e for e in merged_email.get("evidence") or [] if e.get("reg")}
    registered = {}
    for row in sources["registration"].get("registered") or []:
        rid = row.get("id")
        if rid:
            registered[rid] = row
    rows = []
    for item in worklist.get("queue") or []:
        reg = item.get("reg")
        mail = email.get(reg) if reg else None
        reg_row = registered.get(reg) if reg else None
        need, why = remediate.needs_remediation(item)
        revival = remediate.classify_revival_path(item, mail)
        portal_url = item.get("portal") or (reg_row or {}).get("portal")
        rows.append({
            "id": item.get("id"),
            "reg": reg,
            "status": item.get("status"),
            "action": item.get("action"),
            "product": item.get("product"),
            "host": item.get("host"),
            "portal": portal_url,
            "email_stage": (mail or {}).get("stage"),
            "email_bucket": (mail or {}).get("bucket"),
            "reject_reason": (mail or {}).get("reject_reason") or item.get("reason") or "",
            "registration_status": (reg_row or {}).get("status") or (reg_row or {}).get("em_status"),
            "needs_remediation": need,
            "remediation_trigger": why if need else "",
            "revival_path": revival,
            "do_not_resubmit": item.get("action") in {
                "already_submitted_do_not_resubmit", "do_not_autosubmit"
            } or bool(item.get("do_not_restore")),
            "note": item.get("note") or "",
        })
    return {
        "updated": _now(),
        "count": len(rows),
        "articles": rows,
        "email_regs": sorted(email.keys()),
        "registered_ids": sorted(registered.keys()),
        "gmail_history_policy": "full_mailbox_per_reg_no_fixed_window",
    }


def portal_credential_requests(reconciled: dict, daily_state: dict, *, audit_lock: bool) -> list[dict]:
    known_statuses = {
        "awaiting_user",
        "credentials_ready_in_env",
        "satisfied",
        "cancelled",
    }
    existing = {
        r.get("portal_id"): r
        for r in daily_state.get("credential_requests") or []
        if r.get("status") in known_statuses
    }
    out = list(daily_state.get("credential_requests") or [])
    for art in reconciled.get("articles") or []:
        if not art.get("portal"):
            continue
        if art.get("do_not_resubmit") and art.get("email_stage") not in {
            "author_corrections", "pdf_approval_needed", "transfer", "rejected"
        }:
            continue
        needs_check = (
            art.get("status") in {
                "user_reported_registered_check_portal",
                "pending_register",
                "fixing",
            }
            or art.get("email_stage") in {"author_corrections", "pdf_approval_needed", "transfer", "unknown"}
            or (art.get("reg") and not art.get("email_stage"))
        )
        if not needs_check:
            continue
        portal_id = art.get("id") or art.get("reg") or art.get("portal")
        if portal_id in existing:
            continue
        req = creds.CredentialRequest(
            portal_id=str(portal_id),
            portal_url=art["portal"],
            reason=(
                "Audit lock active — tracker will not open the portal; waiting for credentials "
                "and audit-worker release."
                if audit_lock else
                "Portal status re-check required; supply credentials to continue (read-only)."
            ),
            username_hint="",
        ).to_public_dict()
        req["article_id"] = art.get("id")
        req["reg"] = art.get("reg")
        req["audit_lock"] = audit_lock
        out.append(req)
        existing[portal_id] = req
    return out


def load_revival_queue_file(path: Optional[Path]) -> dict:
    """Load either tracker revival JSON ({items:[...]}) or audit revive_queue file."""
    if path is None:
        return _load(REVIVAL_QUEUE, {"items": []})
    raw = _load(path, {})
    if isinstance(raw.get("revive_queue"), list):
        return {"items": normalize_audit_revive_items(raw), "raw_audit": raw}
    return raw if "items" in raw else {"items": raw.get("items") or []}


def run(
    *,
    gmail_export: Optional[Path] = None,
    revival_queue: Optional[Path] = None,
    write: bool = True,
    audit_lock: bool = True,
    write_pack_stubs: bool = False,
    continue_portal: Optional[str] = None,
    prompt_credentials: bool = False,
    user_confirm_action: Optional[str] = None,
) -> dict:
    sources = load_sources()
    if revival_queue is not None:
        loaded = load_revival_queue_file(revival_queue)
        sources["revival_queue"] = loaded
        if loaded.get("raw_audit"):
            sources["audit_revive"] = loaded["raw_audit"]
    log: list[str] = []
    log.append("gmail_history_policy=full_mailbox_per_reg_no_fixed_window")
    log.append(f"audit_owned_paths_readonly={audit_lock or True}")
    audit_items = normalize_audit_revive_items(sources.get("audit_revive") or {})
    log.append(f"audit_revive_queue_items={len(audit_items)}")

    gmail_added = 0
    watermarks = dict(sources["daily_state"].get("gmail_watermarks") or {})
    if gmail_export:
        sources["gmail_overlay"], watermarks, gmail_added = ingest_gmail_export(
            gmail_export, sources["gmail_overlay"], watermarks
        )
        log.append(f"gmail overlay new messages: {gmail_added}")

    # Read-only reconcile — never mutates worklist / email_status
    reconciled = reconcile(sources)
    log.append(f"reconciled articles: {reconciled['count']}")
    log.append(f"known_regs_for_full_history_queries: {len(known_regs(sources))}")

    if user_confirm_action:
        creds.assert_action_allowed(user_confirm_action, user_confirmed=True)
        log.append(f"user confirmed action recorded (not executed by tracker): {user_confirm_action}")

    if continue_portal:
        runtime = creds.load_runtime_credentials(continue_portal, prompt=prompt_credentials)
        if not runtime:
            req = creds.CredentialRequest(
                continue_portal, "", "credentials missing for --continue-portal"
            )
            log.append(req.instruction_fa())
            sources["daily_state"].setdefault("credential_requests", []).append(req.to_public_dict())
        else:
            log.append(
                f"credentials present in-memory for {continue_portal}; "
                "portal browser check still blocked while audit_lock=" + str(audit_lock)
            )
            for r in sources["daily_state"].get("credential_requests") or []:
                if r.get("portal_id") == continue_portal:
                    r["status"] = "credentials_ready_in_env"
                    r.pop("password", None)

    sources["daily_state"]["credential_requests"] = portal_credential_requests(
        reconciled, sources["daily_state"], audit_lock=audit_lock
    )
    sources["daily_state"]["portal_lock"] = {
        "audit_lock": audit_lock,
        "audit_branch": AUDIT_BRANCH_DEFAULT,
        "note": (
            "OFF. Audit PRs have landed. Correction tasks may mirror onto the worklist. "
            "articles_daily still does not rewrite email_status, registration, or ARTICLES.md."
            if not audit_lock else
            "ON until audit PR lands. Tracker must not write email_status / registration / "
            "worklist / ARTICLES.md. Clear with --no-audit-lock after merge."
        ),
        "updated": _now(),
    }
    sources["daily_state"]["gmail_watermarks"] = watermarks
    sources["daily_state"]["gmail_history_policy"] = "full_mailbox_per_reg_no_fixed_window"
    sources["daily_state"]["updated"] = _now()

    # Deduplicate: --revival-queue already normalized into revival_queue.items;
    # do not also append the same audit_items twice.
    seen_force: set[str] = set()
    force_items: list[dict] = []
    for item in (
        list(sources["force_queue"].get("items") or [])
        + list(sources["revival_queue"].get("items") or [])
        + active_revive_force_items(audit_items)
    ):
        if item.get("track_mode") in {"monitor", "portal_action"}:
            continue
        key = str(item.get("id") or item.get("reg") or "")
        if key and key in seen_force:
            continue
        if key:
            seen_force.add(key)
        force_items.append(item)
    jobs = remediate.collect_jobs(
        sources["worklist"],
        sources["reason_map"],
        force_items=force_items,
        email_by_reg={
            e.get("reg"): e
            for e in merge_email_evidence(sources["email_status"], sources["gmail_overlay"]).get("evidence") or []
            if e.get("reg")
        },
    )
    log.append(f"remediation/revival jobs queued: {len(jobs)}")
    mutate_pending = list((sources.get("audit_revive") or {}).get("mutate_actions_awaiting_user_confirm") or [])
    portal_blocker = (sources.get("audit_revive") or {}).get("portal_login_blocker") or {}
    portal_action_items = [i for i in audit_items if i.get("track_mode") == "portal_action"]
    monitor_items = [i for i in audit_items if i.get("track_mode") == "monitor"]
    focus_items = [i for i in audit_items if i.get("id") in REVIVE_FOCUS_IDS]

    stubs = []
    if write_pack_stubs:
        base = ROOT / "outputs" / "articles_remediation_stubs"
        for job in jobs:
            stubs.append(str(remediate.render_pack_stub(job, base / job["article_id"]).relative_to(ROOT)))

    report = {
        "updated": _now(),
        "gmail_account": GMAIL_ACCOUNT,
        "audit_lock": audit_lock,
        "audit_branch": AUDIT_BRANCH_DEFAULT,
        "gmail_history_policy": "full_mailbox_per_reg_no_fixed_window",
        "gmail_new_messages": gmail_added,
        "gmail_queries_sample": gmail_queries_for_articles(known_regs(sources)[:5]),
        "known_regs": len(known_regs(sources)),
        "worklist_annotations": 0,  # never rewrite worklist
        "reconciled_count": reconciled["count"],
        "needs_remediation": sum(1 for a in reconciled["articles"] if a["needs_remediation"]),
        "do_not_resubmit": sum(1 for a in reconciled["articles"] if a["do_not_resubmit"]),
        "credential_requests_open": sum(
            1 for r in sources["daily_state"].get("credential_requests") or []
            if r.get("status") == "awaiting_user"
        ),
        "remediation_jobs": len(jobs),
        "audit_revive_items": len(audit_items),
        "revive_force_items": len(force_items),
        "revive_job_ids": [
            j.get("article_id") for j in jobs
            if (j.get("source_item") or {}).get("action") or str(j.get("trigger", "")).startswith("force")
            or j.get("article_id") in REVIVE_FOCUS_IDS
        ],
        "revival_paths": {
            "scientific_upgrade_trl5": sum(1 for j in jobs if j.get("revival_path", {}).get("kind") == "scientific_upgrade_trl5"),
            "journal_change": sum(1 for j in jobs if j.get("revival_path", {}).get("kind") == "journal_change"),
        },
        "mutate_actions_awaiting_user_confirm": mutate_pending,
        "portal_action_ids": [i.get("id") for i in portal_action_items],
        "monitor_only_ids": [i.get("id") for i in monitor_items],
        "portal_login_blocker": {
            "account": portal_blocker.get("account"),
            "need": portal_blocker.get("need"),
            "sites_count": len(portal_blocker.get("sites") or []),
            "sites": portal_blocker.get("sites") or [],
            "note": portal_blocker.get("note"),
        } if portal_blocker else {},
        "pack_stubs": stubs,
        "rules": [
            "Source of truth: ARTICLES.md + data/articles_*.json (audit owns status files until its PR lands)",
            "Consume data/articles_revive_queue.json from audit; do not duplicate status fields",
            "Gmail: full history per manuscript id; daily run appends only new message ids",
            "Never store portal passwords in files/repo",
            "Never submit/withdraw/approve without explicit user confirmation (article + action)",
            "Resubmission packs → articles-manuscripts branch+PR only",
        ],
        "log": log,
        "articles_needing_attention": [
            a for a in reconciled["articles"]
            if a["needs_remediation"] or a.get("email_stage") in {
                "author_corrections", "pdf_approval_needed", "transfer", "rejected"
            }
        ],
        "revive_queue_focus": [i.get("id") for i in focus_items],
        "revive_queue_all": [i.get("id") for i in audit_items],
    }

    # Persian Excel registry (tracker-owned outputs under exports/articles/).
    excel_info: dict = {}
    try:
        from . import articles_registry_xlsx as registry_xlsx

        pending_notes = [
            f"audit_lock={'ON' if audit_lock else 'OFF'}",
            f"mutate_actions_pending={len(mutate_pending)}",
            "PC clones folder is not reachable from cloud; canonical export is exports/articles/",
        ]
        if portal_blocker.get("need"):
            pending_notes.append(f"portal_login_blocker: {portal_blocker.get('need')}")
        for m in mutate_pending[:20]:
            pending_notes.append(
                f"pending mutate: {m.get('article')} — {m.get('action')} ({m.get('reg')})"
            )
        if write:
            # Excel reads email evidence by path. Pass the tracker overlay merged
            # over the audit mirror so new Gmail decisions classify, without writing
            # the audit-owned email_status file.
            merged_for_excel = merge_email_evidence(
                sources["email_status"], sources["gmail_overlay"]
            )
            merged_email_path = DATA_DIR / "articles_tracker_email_merged.json"
            _save(merged_email_path, merged_for_excel)
            log.append(
                "excel uses tracker gmail overlay merged over email_status; audit file not written"
            )
            excel_info = registry_xlsx.export_registry(
                pending_notes=pending_notes,
                sync_tasks=True,
                audit_lock=audit_lock,
                email_status_path=merged_email_path,
            )
            corr = excel_info.get("correction_tasks") or {}
            log.append(
                f"excel_registry rows={excel_info.get('count')} path={excel_info.get('latest_xlsx')}"
            )
            log.append(
                f"correction_tasks open={corr.get('open', 0)} created={corr.get('created_this_run', 0)} "
                f"by_performer={corr.get('created_by_performer')}"
            )
        else:
            rows = registry_xlsx.build_rows()
            excel_info = {
                "count": len(rows),
                "status_counts": {
                    k: sum(1 for r in rows if r.get("article_status") == k)
                    for k in registry_xlsx.STATUS_VALUES
                },
                "latest_xlsx": str(registry_xlsx.EXPORT_DIR.relative_to(ROOT) / "latest.xlsx"),
                "export_dir": str(registry_xlsx.EXPORT_DIR.relative_to(ROOT)),
                "dry_run": True,
            }
            log.append(f"excel_registry dry-run rows={excel_info.get('count')}")
    except Exception as exc:  # pragma: no cover - surfaced in report/log
        excel_info = {"error": str(exc)}
        log.append(f"excel_registry_error={exc}")

    report["excel_registry"] = excel_info
    sheet_cfg = load_google_sheet_config()
    previous_report = _load(DAILY_REPORT, {})
    report["google_sheet"] = {
        "title": sheet_cfg.get("title"),
        "url": sheet_cfg.get("url"),
        "spreadsheet_id": sheet_cfg.get("spreadsheet_id"),
        "sync_mode": sheet_cfg.get("sync_mode") or "browser_overwrite_in_place",
        "note": (
            "Daily Automation must overwrite this spreadsheet in place from "
            "exports/articles/latest.xlsx (same sheets/columns). No new Sheet versions."
        ),
    }
    report["full_daily_summary"] = build_full_daily_summary(
        report,
        previous_report=previous_report,
        google_sheet=sheet_cfg,
    )

    if write:
        # Never touch AUDIT_OWNED_PATHS / ARTICLES.md
        _save(DAILY_STATE, sources["daily_state"])
        _save(GMAIL_OVERLAY, sources["gmail_overlay"])
        remediate.save_queue(jobs)
        _save(DAILY_REPORT, report)
        if not GOOGLE_SHEET.exists():
            _save(GOOGLE_SHEET, sheet_cfg)
        _save(DATA_DIR / "articles_daily_reconciled.json", reconciled)
        _save(DATA_DIR / "articles_tracker_gmail_queries.json", {
            "updated": _now(),
            "policy": "full_mailbox_per_reg_no_fixed_window",
            "queries": gmail_queries_for_articles(known_regs(sources)),
        })

    return report


def notification_lines(report: dict) -> list[str]:
    lines = [
        f"مقالات — اجرای روزانه {_now()[:16]}",
        f"همگام‌سازی: {report.get('reconciled_count', 0)} مورد · نیاز به اصلاح: {report.get('needs_remediation', 0)} · "
        f"درخواست ورود باز: {report.get('credential_requests_open', 0)}",
        "تاریخچه Gmail: کامل per-reg (بدون پنجرهٔ ثابت)",
        "پورتال: computer-use / desktop browser (EM magic-link via Gmail); mutate فقط با تأیید از پیش",
    ]
    if report.get("audit_lock"):
        lines.append(f"قفل ممیزی فعال — شاخه {report.get('audit_branch')}; فایل‌های وضعیت دست نخورده.")
    rp = report.get("revival_paths") or {}
    if rp:
        lines.append(
            f"مسیر احیا: TRL5={rp.get('scientific_upgrade_trl5', 0)} · تغییر ژورنال={rp.get('journal_change', 0)}"
        )
    focus = report.get("revive_queue_focus") or []
    if focus:
        lines.append(f"صف احیا ممیزی (تمرکز): {', '.join(focus)}")
    portal_actions = report.get("portal_action_ids") or []
    if portal_actions:
        lines.append(f"اقدام پورتال (منتظر تأیید کاربر): {', '.join(portal_actions)}")
    blocker = report.get("portal_login_blocker") or {}
    if blocker.get("need"):
        lines.append(
            f"ورود پورتال لازم: {blocker.get('need')} "
            f"({blocker.get('sites_count', 0)} سایت) — رمز در فایل ذخیره نشود."
        )
    for a in (report.get("articles_needing_attention") or [])[:8]:
        lines.append(f"- {a.get('id') or a.get('reg')}: {a.get('status')} / {a.get('email_stage') or '-'}")
    excel = report.get("excel_registry") or {}
    if excel.get("latest_xlsx") or excel.get("export_dir"):
        counts = excel.get("status_counts") or {}
        lines.append(
            f"اکسل رجیستری: {excel.get('latest_xlsx') or excel.get('export_dir')} "
            f"(n={excel.get('count', 0)}; "
            f"داوری={counts.get('ثبت شده و در انتظار داوری', 0)} · "
            f"انتظار ثبت={counts.get('در انتظار ثبت', 0)} · "
            f"عوض ژورنال={counts.get('ثبت شده و باید ژورنال میزبان عوض شود', 0)} · "
            f"رد فنی={counts.get('به دلیل فقدان بعد فنی رد شده است', 0)})"
        )
    elif excel.get("error"):
        lines.append(f"اکسل رجیستری خطا: {excel.get('error')}")
    corr = (excel.get("correction_tasks") if excel else None) or report.get("correction_tasks") or {}
    if corr:
        cbp = corr.get("created_by_performer") or {}
        by = " · ".join(f"{k}={v}" for k, v in sorted(cbp.items())) or "—"
        closed_by = corr.get("closed_by_performer") or {}
        closed_txt = " · ".join(f"{k}={v}" for k, v in sorted(closed_by.items())) or "—"
        lines.append(
            f"تسک اصلاح: باز={corr.get('open', 0)} · بسته={corr.get('closed', 0)} · "
            f"ایجاد این اجرا={corr.get('created_this_run', 0)} ({by}) · "
            f"بسته این اجرا={corr.get('closed_this_run', 0)} ({closed_txt})"
        )
    summary = report.get("full_daily_summary") or {}
    deltas = summary.get("status_count_deltas_vs_previous") or {}
    if deltas:
        delta_bits = [f"{k}:{v:+d}" for k, v in deltas.items() if v]
        if delta_bits:
            lines.append("Δ وضعیت نسبت به دیروز: " + " · ".join(delta_bits[:8]))
    sheet = report.get("google_sheet") or summary.get("google_sheet") or {}
    if sheet.get("url"):
        lines.append(f"Google Sheet: {sheet.get('url')}")
    else:
        lines.append(
            "Google Sheet: هنوز ایجاد نشده — عنوان "
            f"{sheet.get('title') or 'iPetro Articles Registry (daily)'} "
            "(overwrite in place پس از ایجاد)"
        )
    needs = summary.get("needs_user_input") or []
    if needs:
        lines.append("نیاز به ورودی کاربر: " + " · ".join(needs[:6]))
    return lines
