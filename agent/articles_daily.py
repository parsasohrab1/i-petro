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

This module:
  1) Reconciles email evidence into articles_email_status.json
  2) Diffs worklist vs registration vs email stages
  3) Queues portal credential requests (never stores passwords)
  4) Builds TRL-5 remediation jobs for delays / journal change / scientific upgrade
  5) Writes a daily report under data/

It does NOT log into journal portals by itself in the default daily run. Portal
browser checks are opt-in via --portal-check and still cannot submit/withdraw/approve
without --user-confirm-action.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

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
ARTICLES_MD = ROOT / "ARTICLES.md"

GMAIL_ACCOUNT = "oil.ms.sohrabi@gmail.com"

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
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")


def load_sources() -> dict:
    return {
        "worklist": _load(WORKLIST, {"queue": []}),
        "email_status": _load(EMAIL_STATUS, {"email": GMAIL_ACCOUNT, "evidence": []}),
        "registration": _load(REG_STATUS, {"registered": []}),
        "reject_audit": _load(REJECT_AUDIT, {"ready": []}),
        "reason_map": _load(REASON_MAP, {"items": []}),
        "daily_state": _load(DAILY_STATE, {"credential_requests": [], "portal_lock": {}}),
    }


def ingest_gmail_export(export_path: Path, email_status: dict) -> tuple[dict, int]:
    """Merge a Gmail MCP / IMAP export into articles_email_status.json.

    Expected export shape:
      {"messages":[{"id","subject","from","date","snippet","body","reg"?}], ...}
    or a bare list of message dicts.
    """
    raw = json.loads(export_path.read_text(encoding="utf-8"))
    messages = raw.get("messages") if isinstance(raw, dict) else raw
    if not isinstance(messages, list):
        raise ValueError("gmail export must be a list or {messages: [...]}")

    evidence = list(email_status.get("evidence") or [])
    by_reg = {e.get("reg"): i for i, e in enumerate(evidence) if e.get("reg")}
    added = 0
    for msg in messages:
        reg = msg.get("reg") or _guess_reg(msg.get("subject") or "", msg.get("snippet") or "", msg.get("body") or "")
        if not reg:
            continue
        stage, bucket, note = classify_email(msg)
        row = {
            "reg": reg,
            "subject": (msg.get("subject") or "")[:200],
            "bucket": bucket,
            "stage": stage,
            "from": _short_from(msg.get("from") or ""),
            "date": (msg.get("date") or "")[:10],
            "note": note,
            "source": "gmail_export",
            "updated": _now(),
        }
        if reg in by_reg:
            evidence[by_reg[reg]].update(row)
        else:
            evidence.append(row)
            by_reg[reg] = len(evidence) - 1
            added += 1
    email_status["evidence"] = evidence
    email_status["email"] = email_status.get("email") or GMAIL_ACCOUNT
    email_status["updated"] = _now()
    email_status["note"] = (
        "Latest portal emails for "
        f"{email_status['email']}. Confirmation receipts are not treated as under-review "
        "unless the email says so. Current status is the latest message per manuscript ID."
    )
    return email_status, added


_REG_RE = re.compile(
    r"\b("
    r"[A-Z]{2,12}-[A-Z]?-?\d{2}-\d{4,6}"  # EGYR-D-26-05441, ENB-D-26-10852
    r"|[A-Z]{3,12}\d{5,8}"                 # HYDROL90741, GEOEN47720
    r"|[a-z]{2,12}-\d{4}-\d{5,7}"          # amiajnl-2026-021633, pr-2026-011017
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
    if "reject" in blob or "declined" in blob or "not accept" in blob:
        return "rejected", "todo", "Decision: rejected (from email)."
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


def reconcile(sources: dict) -> dict:
    """Build a unified view of each article id / reg from the SoT JSON files."""
    worklist = sources["worklist"]
    email = {e.get("reg"): e for e in sources["email_status"].get("evidence") or [] if e.get("reg")}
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
            "registration_status": (reg_row or {}).get("status") or (reg_row or {}).get("em_status"),
            "needs_remediation": need,
            "remediation_trigger": why if need else "",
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
    }


def portal_credential_requests(reconciled: dict, daily_state: dict, *, audit_lock: bool) -> list[dict]:
    """Queue credential asks for portals that still need a human-gated check.

    When audit_lock is True (default while the first full audit pass may be running),
    we only record *pending* requests and do not attempt browser login.
    """
    existing = {
        r.get("portal_id"): r
        for r in daily_state.get("credential_requests") or []
        if r.get("status") == "awaiting_user"
    }
    out = list(daily_state.get("credential_requests") or [])
    for art in reconciled.get("articles") or []:
        if not art.get("portal"):
            continue
        # Skip stable done items unless email says action required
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


def apply_worklist_email_hints(worklist: dict, email_status: dict) -> int:
    """Light touch: annotate worklist notes from newer email stages; do not flip do-not-resubmit."""
    by_reg = {e.get("reg"): e for e in email_status.get("evidence") or [] if e.get("reg")}
    changed = 0
    for item in worklist.get("queue") or []:
        reg = item.get("reg")
        mail = by_reg.get(reg) if reg else None
        if not mail:
            continue
        stage = mail.get("stage")
        if stage == "rejected" and item.get("status") not in {"pending_register", "fixing"}:
            if item.get("status") != "rejected_needs_remediation":
                item["status"] = "rejected_needs_remediation"
                item["email_stage"] = stage
                changed += 1
        elif stage in {"author_corrections", "pdf_approval_needed", "transfer"}:
            item["email_stage"] = stage
            if item.get("action") not in {"already_submitted_do_not_resubmit"}:
                # keep action but surface urgency
                note = item.get("note") or ""
                marker = f"[email:{stage}]"
                if marker not in note:
                    item["note"] = (note + " " + marker + " " + (mail.get("note") or "")).strip()
                    changed += 1
        elif stage in {"review", "accepted"} and item.get("status") == "user_reported_registered_check_portal":
            item["status"] = "registered"
            item["email_stage"] = stage
            changed += 1
    if changed:
        worklist["updated"] = _now()
    return changed


def run(
    *,
    gmail_export: Optional[Path] = None,
    write: bool = True,
    audit_lock: bool = True,
    write_pack_stubs: bool = False,
    continue_portal: Optional[str] = None,
    prompt_credentials: bool = False,
    user_confirm_action: Optional[str] = None,
) -> dict:
    sources = load_sources()
    log: list[str] = []

    gmail_added = 0
    if gmail_export:
        sources["email_status"], gmail_added = ingest_gmail_export(gmail_export, sources["email_status"])
        log.append(f"gmail export merged: {gmail_added} new regs")

    wl_changed = apply_worklist_email_hints(sources["worklist"], sources["email_status"])
    log.append(f"worklist email annotations: {wl_changed}")

    reconciled = reconcile(sources)
    log.append(f"reconciled articles: {reconciled['count']}")

    # Credential / portal gate — never auto-act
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
            # Intentionally no browser automation here: presence of credentials is recorded
            # as "ready" without persisting the secret. A human/automation with browser tools
            # may continue read-only after audit_lock is cleared.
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
        "note": (
            "Default ON so the Article status audit worker can finish the first full portal pass "
            "without duplicate logins. Set --no-audit-lock after that pass lands."
        ),
        "updated": _now(),
    }
    sources["daily_state"]["updated"] = _now()

    jobs = remediate.collect_jobs(sources["worklist"], sources["reason_map"])
    log.append(f"remediation jobs queued: {len(jobs)}")

    stubs = []
    if write_pack_stubs:
        base = ROOT / "outputs" / "articles_remediation_stubs"
        for job in jobs:
            stubs.append(str(remediate.render_pack_stub(job, base / job["article_id"]).relative_to(ROOT)))

    report = {
        "updated": _now(),
        "gmail_account": GMAIL_ACCOUNT,
        "audit_lock": audit_lock,
        "gmail_new_regs": gmail_added,
        "worklist_annotations": wl_changed,
        "reconciled_count": reconciled["count"],
        "needs_remediation": sum(1 for a in reconciled["articles"] if a["needs_remediation"]),
        "do_not_resubmit": sum(1 for a in reconciled["articles"] if a["do_not_resubmit"]),
        "credential_requests_open": sum(
            1 for r in sources["daily_state"].get("credential_requests") or []
            if r.get("status") == "awaiting_user"
        ),
        "remediation_jobs": len(jobs),
        "pack_stubs": stubs,
        "rules": [
            "Source of truth: ARTICLES.md + data/articles_*.json",
            "Never store portal passwords in files/repo",
            "Never submit/withdraw/approve without --user-confirm-action",
            "Resubmission packs → articles-manuscripts branch+PR only",
        ],
        "log": log,
        "articles_needing_attention": [
            a for a in reconciled["articles"]
            if a["needs_remediation"] or a.get("email_stage") in {
                "author_corrections", "pdf_approval_needed", "transfer", "rejected"
            }
        ],
    }

    if write:
        _save(EMAIL_STATUS, sources["email_status"])
        _save(WORKLIST, sources["worklist"])
        _save(DAILY_STATE, sources["daily_state"])
        remediate.save_queue(jobs)
        _save(DAILY_REPORT, report)
        # reconciled snapshot for dashboards / audit handoff
        _save(DATA_DIR / "articles_daily_reconciled.json", reconciled)

    return report


def notification_lines(report: dict) -> list[str]:
    lines = [
        f"📚 مقالات — اجرای روزانه {_now()[:16]}",
        f"همگام‌سازی: {report.get('reconciled_count', 0)} مورد · نیاز به اصلاح: {report.get('needs_remediation', 0)} · "
        f"درخواست ورود باز: {report.get('credential_requests_open', 0)}",
    ]
    if report.get("audit_lock"):
        lines.append("قفل ممیزی پورتال فعال است (بدون لاگین موازی).")
    for a in (report.get("articles_needing_attention") or [])[:8]:
        lines.append(f"- {a.get('id') or a.get('reg')}: {a.get('status')} / {a.get('email_stage') or '-'}")
    return lines
