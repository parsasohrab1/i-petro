"""Idempotent correction tasks for rejected / journal-change / sent-back articles.

Rule: corrective work is executed by the AI agent (Cursor). No person is
assigned as correction owner. The original manuscript performer
(نام انجام‌دهنده) is retained only as a historical field.

Tracker-owned source of truth while audit_lock is ON:
  data/articles_correction_tasks.json

When audit_lock is OFF, the same list is mirrored onto
  data/articles_worklist.json → correction_tasks
without rewriting audit status fields on queue items except linking
correction_task_id (never assigning a human for corrections).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from .config import DATA_DIR, ROOT

# Keep status labels as plain strings to avoid circular import with articles_registry_xlsx.
STATUS_REGISTERED_REVIEW = "ثبت شده و در انتظار داوری"
STATUS_AWAITING_REG = "در انتظار ثبت"
STATUS_CHANGE_JOURNAL = "ثبت شده و باید ژورنال میزبان عوض شود"
STATUS_TECH_REJECT = "رد فنی / نوآوری / اعتبارسنجی ناکافی"
STATUS_RETURNED_AUTHOR = "بازگشت برای اصلاحات نویسنده (نه رد علمی)"
STATUS_DESK_REJECTED = "رد اداری؛ امکان ارسال پس از رفع الزامات"
STATUS_EDITORIAL_REJECT = "رد سردبیری / عدم تناسب یا اولویت ژورنال"
STATUS_REJECTED_UNSPECIFIED = "رد شده؛ علت اختصاصی نیازمند بررسی"
STATUS_TRANSFER_PENDING = "پیشنهاد انتقال؛ تصمیم نویسنده لازم است"
STATUS_TRANSFERRED = "انتقال انجام شد؛ ارسال جدید در ژورنال مقصد"
DEFAULT_AUTHOR = "Mohammad Parsa Sohrabi"
CORRECTION_EXECUTOR = "AI agent (Cursor)"
RULE_AI_AGENT = "ai_agent_executes_corrections_original_performer_historical"

CORRECTION_TASKS = DATA_DIR / "articles_correction_tasks.json"
WORKLIST = DATA_DIR / "articles_worklist.json"
PLATFORM_EXPORT = DATA_DIR / "platform_export" / "tasks"

TASK_PREFIX = "art_corr_"
TASK_OPEN = "باز"
TASK_DONE = "بسته"
TASK_OPEN_EN = "open"
TASK_DONE_EN = "done"

# Historical performer display-name → optional platform member id (not used for corrections).
PERFORMER_MEMBER_IDS: dict[str, str] = {
    "Mohammad Parsa Sohrabi": "u_wkYVENUWhKHbzAbbeiMiOg",
    "محمد پارسا سهرابی": "u_wkYVENUWhKHbzAbbeiMiOg",
    "پارسا بابایی": "u_3czIynzDj3Ni9EAS_R637g",
    "امیر طاها": "",
}

ACTION_TECH = "ارتقای فنی تا TRL5 و ثبت مجدد"
ACTION_JOURNAL = "تغییر ژورنال میزبان و ثبت مجدد"
ACTION_SENT_BACK = "تکمیل Sent Back / اصلاح و ارسال مجدد"
ACTION_RESUBMIT = "تکمیل ثبت / ارسال مجدد"
ACTION_PORTAL = "اقدام پورتال (withdraw/delete/decline) سپس اصلاح و ثبت مجدد"
ACTION_TRANSFERRED = "انتقال انجام شد؛ پیگیری فقط در شناسه ارسال جدید"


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


def _norm(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def task_id_for(article_id: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(article_id or "unknown")).strip("_")[:80]
    return f"{TASK_PREFIX}{slug or 'unknown'}"


def _is_sent_back(row: dict) -> bool:
    wl = _norm(row.get("_worklist_status")).lower()
    portal = f"{_norm(row.get('_portal_status'))} {_norm(row.get('_portal_folder'))}".lower()
    email = _norm(row.get("_email_stage")).lower()
    blob = " ".join([wl, portal, email, _norm(row.get("_final_status")).lower()])
    status = row.get("article_status") or ""
    if status in {STATUS_RETURNED_AUTHOR, STATUS_DESK_REJECTED}:
        return True
    return (
        "sent_back" in blob
        or "sent back" in blob
        or "author correction" in blob
        or "author_corrections" in blob
        or email in {"author_corrections", "transfer"}
    )


PORTAL_MUTATE_HINTS = ("withdraw", "unsubmit", "delete", "decline all", "decline transfer")


def portal_mutates_for(row: dict) -> list[str]:
    """Only real portal mutate actions attached to this row — not revive user_must notes."""
    out: list[str] = []
    for item in row.get("portal_mutates") or []:
        text = _norm(item)
        if text:
            out.append(text)
    return list(dict.fromkeys(out))


def needs_correction_task(row: dict) -> bool:
    """True when the article still needs corrective / portal follow-up.

    Exact portal mutates always need action (e.g. withdraw a cover-letter submission).
    Slice outcomes marked do-not-resubmit do not need a new correction task.
    Otherwise trust classified registered/review — do not open from inherited sent-back noise.
    True sent-back/transfer rows classify as awaiting and still get tasks.
    """
    if row.get("_covered_by"):
        return False
    if row.get("_review_only"):
        return True
    if is_registered_clean(row):
        return False
    if portal_mutates_for(row):
        return True
    status = row.get("article_status") or ""
    if status == STATUS_REGISTERED_REVIEW:
        return False
    if status in {
        STATUS_TECH_REJECT,
        STATUS_CHANGE_JOURNAL,
        STATUS_RETURNED_AUTHOR,
        STATUS_DESK_REJECTED,
        STATUS_EDITORIAL_REJECT,
    }:
        return True
    if _is_sent_back(row):
        return True
    return False


OUTCOME_REGISTERED = "already registered / do not resubmit"


def is_registered_clean(row: dict) -> bool:
    """Close when registered/review (no portal mutates) or slice outcome says do-not-resubmit.

    Slice do-not-resubmit wins over inherited portal_mutate noise on the same product family.
    """
    outcome = _norm(row.get("correction_outcome")).lower()
    if row.get("article_status") == STATUS_TRANSFERRED:
        return True
    if outcome == OUTCOME_REGISTERED or "do not resubmit" in outcome:
        return True
    if portal_mutates_for(row):
        return False
    if row.get("article_status") == STATUS_REGISTERED_REVIEW:
        return True
    return False


def prefer_task(existing: Optional[dict], candidate: dict) -> dict:
    """When several tasks share an article/reg key, keep an open task over a closed one."""
    if not existing:
        return candidate
    if existing.get("status") == TASK_OPEN:
        return existing
    if candidate.get("status") == TASK_OPEN:
        return candidate
    return existing


def index_tasks_by_article(tasks: list[dict]) -> dict[str, dict]:
    by_aid: dict[str, dict] = {}
    for t in tasks:
        aid = _norm(t.get("article_id"))
        if not aid:
            continue
        by_aid[aid] = prefer_task(by_aid.get(aid), t)
    return by_aid


def manuscript_reg_key(row: dict) -> str:
    """Only a real manuscript reg — never fall back to article id / scraped pending text."""
    return _norm(row.get("reg")).upper()


def required_action_for(row: dict) -> str:
    status = row.get("article_status") or ""
    if status == STATUS_TRANSFERRED:
        return ACTION_TRANSFERRED
    if status in {STATUS_CHANGE_JOURNAL, STATUS_EDITORIAL_REJECT}:
        return ACTION_JOURNAL
    if status in {STATUS_RETURNED_AUTHOR, STATUS_DESK_REJECTED}:
        return ACTION_SENT_BACK
    if _is_sent_back(row):
        return ACTION_SENT_BACK
    if status == STATUS_TECH_REJECT:
        return ACTION_TECH
    if portal_mutates_for(row):
        return ACTION_PORTAL
    path = _norm(row.get("_revive_path")).lower()
    if "change_journal" in path:
        return ACTION_JOURNAL
    if "technical" in path or "trl" in path:
        return ACTION_TECH
    return ACTION_RESUBMIT


def next_step_for(row: dict, action: str) -> str:
    if row.get("article_status") == STATUS_TRANSFERRED:
        followup = _norm(row.get("linked_current_reg") or row.get("followup_submission_id"))
        followup_status = _norm(row.get("followup_status"))
        if followup:
            suffix = f"؛ وضعیت پرونده مقصد: {followup_status}" if followup_status else ""
            return f"انتقال تکمیل شد؛ پرونده قبلی را مجدداً ارسال نکنید؛ پیگیری فقط در {followup}{suffix}"
        return "انتقال تکمیل شد؛ پرونده قبلی را مجدداً ارسال نکنید؛ شناسه پرونده مقصد را بررسی کنید"
    parts = [action]
    host = _norm(row.get("journal"))
    if host:
        parts.append(f"مقصد: {host}")
    pending = row.get("pending") or []
    if pending:
        parts.append(f"پورتال: {pending[0]}")
    revive = _norm(row.get("_revive_path"))
    if revive:
        parts.append(f"مسیر احیا: {revive}")
    return " · ".join(parts)


def evidence_id_for(row: dict) -> str:
    reg_id = _norm(row.get("reg"))
    if reg_id:
        return reg_id
    pending = row.get("pending") or []
    for p in pending:
        m = re.search(r"[A-Z]{2,}[A-Z0-9\-]*\d{3,}", str(p))
        if m:
            return m.group(0)
    return _norm(row.get("id"))


def stage_label_for(row: dict) -> str:
    for key in ("_portal_status", "_email_stage", "_worklist_status", "_final_status"):
        val = _norm(row.get(key))
        if val:
            return val
    return row.get("article_status") or ""


def due_date_iso(days: int = 7) -> str:
    return (datetime.now(timezone.utc).astimezone() + timedelta(days=days)).date().isoformat()


def _historical_performer(row: dict, existing: Optional[dict] = None) -> str:
    """Original manuscript performer — never the correction executor."""
    for source in (
        (existing or {}).get("original_performer"),
        row.get("original_performer"),
        row.get("performer"),
    ):
        name = _norm(source)
        if name and name != CORRECTION_EXECUTOR:
            return name
    # Legacy tasks stored the human in assignee_name before AI-agent ownership.
    legacy = _norm((existing or {}).get("assignee_name"))
    if legacy and legacy != CORRECTION_EXECUTOR:
        return legacy
    return DEFAULT_AUTHOR


def build_task_from_row(row: dict, *, existing: Optional[dict] = None) -> dict:
    article_id = _norm(row.get("id")) or evidence_id_for(row) or "unknown"
    tid = (existing or {}).get("id") or task_id_for(article_id)
    original_performer = _historical_performer(row, existing)
    outcome = _norm(row.get("correction_outcome") or (existing or {}).get("correction_outcome"))
    portal_action = _norm(row.get("portal_action_exact") or (existing or {}).get("portal_action_exact"))
    remaining_gaps = _norm(row.get("remaining_gaps") or (existing or {}).get("remaining_gaps"))
    target_journal = _norm(row.get("target_journal") or row.get("journal") or (existing or {}).get("target_journal"))
    pack_path = _norm(row.get("pack_path") or (existing or {}).get("pack_path"))
    # Seed outcome onto the row so close/need helpers see slice results.
    if outcome and not row.get("correction_outcome"):
        row = {**row, "correction_outcome": outcome}
    action = required_action_for(row)
    # Prefer slice-preserved required_action when present and outcome is set.
    if outcome and _norm((existing or {}).get("required_action")):
        # Keep portal / monitor wording from the slice sync for outcome rows.
        if outcome == OUTCOME_REGISTERED or portal_action or outcome.startswith("ready"):
            action = _norm((existing or {}).get("required_action")) or action
    registered = is_registered_clean(row)
    status = TASK_DONE if registered else TASK_OPEN
    status_en = TASK_DONE_EN if registered else TASK_OPEN_EN
    now = _now()
    # Keep manuscript `reg` separate from display evidence_id (which may fall back to article id).
    reg_value = manuscript_reg_key(row) or _norm((existing or {}).get("reg")).upper()
    evidence = evidence_id_for(row)
    correction_actions = {ACTION_TECH, ACTION_JOURNAL, ACTION_SENT_BACK, ACTION_PORTAL}
    opened_for = _norm((existing or {}).get("opened_for"))
    if not opened_for:
        prev_action = _norm((existing or {}).get("required_action"))
        if prev_action in correction_actions:
            opened_for = prev_action
        elif portal_mutates_for(row):
            opened_for = ACTION_PORTAL
        elif _is_sent_back(row):
            opened_for = ACTION_SENT_BACK
        elif (row.get("article_status") or "") in {STATUS_CHANGE_JOURNAL, STATUS_EDITORIAL_REJECT}:
            opened_for = ACTION_JOURNAL
        elif (row.get("article_status") or "") in {STATUS_RETURNED_AUTHOR, STATUS_DESK_REJECTED}:
            opened_for = ACTION_SENT_BACK
        elif (row.get("article_status") or "") == STATUS_TECH_REJECT:
            opened_for = ACTION_TECH
        else:
            opened_for = action
    next_step = _norm((existing or {}).get("next_step")) if outcome else ""
    if not next_step:
        next_step = next_step_for(row, action)
        if outcome and (row.get("article_status") != STATUS_TRANSFERRED):
            next_step = outcome if not portal_action else f"{outcome} · {portal_action}"
            if remaining_gaps and remaining_gaps not in next_step:
                next_step = f"{next_step} · gaps: {remaining_gaps}"
    if row.get("article_status") == STATUS_TRANSFERRED:
        # A completed transfer supersedes stale technical/resubmission wording on
        # the historical source task; the active follow-up ID is now authoritative.
        next_step = next_step_for(row, action)
    # A verified hold takes precedence over stale instructions from prior exports.
    if row.get("_review_only"):
        action = opened_for = row["_review_only"]
        next_step = row["next_action"]
        portal_action = "Review only; no submission, transfer, withdrawal or payment."
    task = {
        "id": tid,
        "article_id": article_id,
        "title": _norm(row.get("title")) or article_id,
        "journal": target_journal or _norm(row.get("journal")),
        "reg": reg_value,
        # Correction executor is always the AI agent — never a person.
        "assignee_name": CORRECTION_EXECUTOR,
        "assignee": "",
        "original_performer": original_performer,
        "required_action": action,
        "opened_for": opened_for,
        "next_step": next_step,
        "correction_outcome": outcome,
        "portal_action_exact": portal_action,
        "remaining_gaps": remaining_gaps,
        "target_journal": target_journal,
        "pack_path": pack_path,
        "evidence_id": evidence,
        "stage": stage_label_for(row),
        "article_status": row.get("article_status") or "",
        "due": (existing or {}).get("due") or due_date_iso(7),
        "status": status,
        "status_en": status_en,
        "kind": "submit",
        "related_record_type": "article",
        "related_record_id": article_id,
        "source": "articles_daily_correction_sync",
        "executed_by": CORRECTION_EXECUTOR,
        "created": (existing or {}).get("created") or now,
        "updated": now,
    }
    if row.get("decision_class") == "poster_abstract_accepted":
        task["due"] = row.get("correction_due") or task["due"]
        task["stage"] = row["article_status"]
    if status == TASK_DONE and existing and existing.get("status") != TASK_DONE:
        task["closed_at"] = now
        task["closed_reason"] = (
            "transfer_completed" if row.get("article_status") == STATUS_TRANSFERRED else "article_registered"
        )
    elif existing and existing.get("closed_at") and status == TASK_DONE:
        task["closed_at"] = existing.get("closed_at")
        task["closed_reason"] = (
            "transfer_completed" if row.get("article_status") == STATUS_TRANSFERRED
            else (existing.get("closed_reason") or "article_registered")
        )
    return task


def sync_correction_tasks(
    rows: list[dict],
    *,
    path: Path | None = None,
    worklist_path: Path | None = None,
    audit_lock: bool = True,
    write_platform_export: bool = True,
) -> dict:
    """Create/update/close correction tasks idempotently. Returns summary + tasks."""
    path = path or CORRECTION_TASKS
    worklist_path = worklist_path or WORKLIST
    prev = _load(path, {"tasks": []})
    by_article: dict[str, dict] = {}
    by_reg: dict[str, dict] = {}
    by_id: dict[str, dict] = {}
    for t in prev.get("tasks") or []:
        if t.get("id"):
            by_id[t["id"]] = t
        aid = _norm(t.get("article_id"))
        if aid:
            by_article[aid] = prefer_task(by_article.get(aid), t)
        # Index only real manuscript regs — never evidence_id / article-id fallbacks.
        reg_key = _norm(t.get("reg")).upper()
        if reg_key:
            by_reg[reg_key] = prefer_task(by_reg.get(reg_key), t)

    tasks: list[dict] = []
    created = 0
    updated = 0
    closed = 0
    reopened = 0
    created_by_performer: Counter[str] = Counter()

    seen_articles: set[str] = set()
    seen_regs: set[str] = set()
    seen_task_ids: set[str] = set()

    def _attach(row: dict, task: dict) -> None:
        row["correction_owner"] = CORRECTION_EXECUTOR
        row["original_performer"] = task.get("original_performer") or row.get("performer") or DEFAULT_AUTHOR
        row["correction_task_id"] = task["id"]
        row["correction_task_status"] = task["status"]
        row["correction_due"] = task.get("due") or ""
        row["correction_outcome"] = task.get("correction_outcome") or row.get("correction_outcome") or ""
        row["portal_action_exact"] = task.get("portal_action_exact") or row.get("portal_action_exact") or ""
        row["remaining_gaps"] = task.get("remaining_gaps") or row.get("remaining_gaps") or ""
        row["next_action"] = task.get("next_step") or task["required_action"]
        row["action_owner_stage"] = f"{CORRECTION_EXECUTOR} / {task.get('stage') or '—'}"
        row["evidence_id"] = task["evidence_id"]
        row["handled"] = HANDLED_FROM_TASK(task)

    for row in rows:
        aid = _norm(row.get("id"))
        if not aid:
            continue
        reg_key = manuscript_reg_key(row)
        existing = (
            by_article.get(aid)
            or (by_reg.get(reg_key) if reg_key else None)
            or by_id.get(task_id_for(aid))
        )
        # Carry slice outcomes from prior sync onto the row before need/close checks.
        if existing:
            for key in (
                "correction_outcome",
                "portal_action_exact",
                "remaining_gaps",
                "target_journal",
                "pack_path",
                "original_performer",
            ):
                if existing.get(key) and not row.get(key):
                    row[key] = existing[key]
        need = needs_correction_task(row)
        # Avoid creating a second open task for the same manuscript id/reg.
        if existing and existing.get("id") in seen_task_ids:
            # Another row already owns this task; just attach.
            _attach(row, existing)
            seen_articles.add(aid)
            if reg_key:
                seen_regs.add(reg_key)
            continue

        if not need and not existing:
            continue

        if not need and existing and is_registered_clean(row):
            task = build_task_from_row(row, existing=existing)
            if existing.get("status") != TASK_DONE:
                closed += 1
            tasks.append(task)
            seen_task_ids.add(task["id"])
            seen_articles.add(aid)
            if reg_key:
                seen_regs.add(reg_key)
            _attach(row, task)
            continue

        if not need and existing:
            # Keep open through awaiting/resubmit only when the task was opened for a
            # real correction (reject / journal / sent-back / portal). Otherwise close
            # stale tasks on plain awaiting rows (e.g. s_iqim).
            task = build_task_from_row(row, existing=existing)
            opened_for = _norm(existing.get("opened_for") or existing.get("required_action"))
            # Portal-only opens close once mutates clear (need becomes false). Keep
            # reject/journal/sent-back tasks open through awaiting resubmit.
            # Never keep open when slice outcome already says do-not-resubmit.
            keep_open = (
                (row.get("article_status") or "") == STATUS_AWAITING_REG
                and opened_for
                in {
                    ACTION_TECH,
                    ACTION_JOURNAL,
                    ACTION_SENT_BACK,
                }
                and not is_registered_clean(row)
            )
            if keep_open:
                task["status"] = TASK_OPEN
                task["status_en"] = TASK_OPEN_EN
                task.pop("closed_at", None)
                task.pop("closed_reason", None)
                updated += 1
            else:
                task["status"] = TASK_DONE
                task["status_en"] = TASK_DONE_EN
                if existing.get("status") != TASK_DONE:
                    task["closed_at"] = _now()
                    task["closed_reason"] = "no_longer_needs_correction"
                    closed += 1
                else:
                    task["closed_at"] = existing.get("closed_at") or task.get("closed_at")
                    task["closed_reason"] = existing.get("closed_reason") or "no_longer_needs_correction"
                    updated += 1
            tasks.append(task)
            seen_task_ids.add(task["id"])
            seen_articles.add(aid)
            if reg_key:
                seen_regs.add(reg_key)
            _attach(row, task)
            continue

        task = build_task_from_row(row, existing=existing)
        if not existing:
            created += 1
            created_by_performer[CORRECTION_EXECUTOR] += 1
        else:
            updated += 1
            if existing.get("status") == TASK_DONE and task["status"] == TASK_OPEN:
                reopened += 1
            if existing.get("status") != TASK_DONE and task["status"] == TASK_DONE:
                closed += 1
        tasks.append(task)
        seen_task_ids.add(task["id"])
        seen_articles.add(aid)
        if reg_key:
            seen_regs.add(reg_key)
        _attach(row, task)

    # Preserve tasks not covered by current rows. Close open duplicates that share a
    # reg/article_id already represented by a kept task; always keep already-closed dups.
    for t in prev.get("tasks") or []:
        tid = t.get("id")
        aid = _norm(t.get("article_id"))
        reg_key = _norm(t.get("reg")).upper()
        if tid and tid in seen_task_ids:
            continue
        if aid and aid in seen_articles:
            if t.get("status") == TASK_OPEN:
                dup = dict(t)
                dup["status"] = TASK_DONE
                dup["status_en"] = TASK_DONE_EN
                dup["updated"] = _now()
                dup["closed_at"] = _now()
                dup["closed_reason"] = "duplicate_of_current_row"
                closed += 1
                tasks.append(dup)
            else:
                tasks.append(t)
            if tid:
                seen_task_ids.add(tid)
            continue
        if reg_key and reg_key in seen_regs:
            if t.get("status") == TASK_OPEN:
                dup = dict(t)
                dup["status"] = TASK_DONE
                dup["status_en"] = TASK_DONE_EN
                dup["updated"] = _now()
                dup["closed_at"] = _now()
                dup["closed_reason"] = "duplicate_reg"
                closed += 1
                tasks.append(dup)
            else:
                tasks.append(t)
            if tid:
                seen_task_ids.add(tid)
            continue
        if tid:
            tasks.append(t)
            seen_task_ids.add(tid)

    tasks.sort(key=lambda t: (0 if t.get("status") == TASK_OPEN else 1, _norm(t.get("title")).lower()))
    payload = {
        "updated": _now(),
        "source": "articles_daily_correction_sync",
        "rule": RULE_AI_AGENT,
        "correction_executor": CORRECTION_EXECUTOR,
        "count": len(tasks),
        "open": sum(1 for t in tasks if t.get("status") == TASK_OPEN),
        "closed": sum(1 for t in tasks if t.get("status") == TASK_DONE),
        "created_this_run": created,
        "updated_this_run": updated,
        "closed_this_run": closed,
        "reopened_this_run": reopened,
        "created_by_performer": dict(created_by_performer),
        "tasks": tasks,
    }
    _save(path, payload)

    worklist_synced = False
    if not audit_lock:
        worklist_synced = mirror_into_worklist(tasks, worklist_path)

    platform_writes = []
    if write_platform_export:
        platform_writes = export_platform_tasks(tasks)

    # Attach task fields for rows that already had tasks from previous runs.
    # Prefer open tasks when closed duplicates share the same article_id.
    by_aid = index_tasks_by_article(tasks)
    for row in rows:
        aid = _norm(row.get("id"))
        t = by_aid.get(aid)
        if not t:
            continue
        row["correction_owner"] = CORRECTION_EXECUTOR
        row["original_performer"] = t.get("original_performer") or row.get("performer")
        row["correction_task_id"] = t.get("id")
        row["correction_task_status"] = t.get("status")
        row["correction_due"] = t.get("due") or ""
        row["correction_outcome"] = t.get("correction_outcome") or row.get("correction_outcome") or ""
        row["portal_action_exact"] = t.get("portal_action_exact") or row.get("portal_action_exact") or ""
        if not row.get("next_action"):
            row["next_action"] = t.get("next_step") or t.get("required_action")
        if not row.get("evidence_id"):
            row["evidence_id"] = t.get("evidence_id")
        if not row.get("handled"):
            row["handled"] = HANDLED_FROM_TASK(t)

    return {
        "path": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        "count": len(tasks),
        "open": payload["open"],
        "closed": payload["closed"],
        "created_this_run": created,
        "updated_this_run": updated,
        "closed_this_run": closed,
        "reopened_this_run": reopened,
        "created_by_performer": dict(created_by_performer),
        "worklist_synced": worklist_synced,
        "platform_exports": len(platform_writes),
        "tasks": tasks,
    }


def HANDLED_FROM_TASK(task: dict) -> str:
    if task.get("status") == TASK_DONE:
        return "انجام‌شده"
    return "انجام‌نشده"


def mirror_into_worklist(tasks: list[dict], worklist_path: Path = WORKLIST) -> bool:
    """Write correction_tasks onto worklist and link queue items (audit_lock OFF only)."""
    wl = _load(worklist_path, {"queue": []})
    wl["correction_tasks"] = tasks
    wl["correction_tasks_updated"] = _now()
    by_aid = index_tasks_by_article(tasks)
    by_reg: dict[str, dict] = {}
    for t in tasks:
        reg_key = _norm(t.get("reg")).upper()
        if reg_key:
            by_reg[reg_key] = prefer_task(by_reg.get(reg_key), t)
    for item in wl.get("queue") or []:
        aid = _norm(item.get("id"))
        reg_id = _norm(item.get("reg")).upper()
        t = by_aid.get(aid) or by_reg.get(reg_id)
        if not t:
            continue
        item["correction_task_id"] = t["id"]
        item["correction_task_status"] = t["status"]
        item["correction_executor"] = CORRECTION_EXECUTOR
        item["original_performer"] = t.get("original_performer") or item.get("original_performer")
        # Do not assign corrections to any person.
        if item.get("assignee") in {
            "Mohammad Parsa Sohrabi",
            "محمد پارسا سهرابی",
            PERFORMER_MEMBER_IDS.get("Mohammad Parsa Sohrabi"),
        }:
            item["assignee"] = ""
        item["correction_required_action"] = t.get("required_action")
        item["correction_outcome"] = t.get("correction_outcome") or ""
        item["correction_evidence_id"] = t.get("evidence_id")
    _save(worklist_path, wl)
    return True


def export_platform_tasks(tasks: list[dict], export_dir: Path | None = None) -> list[dict]:
    """Create-only JSON docs for ArtifactData import (kind=submit → Articles area)."""
    export_dir = export_dir or PLATFORM_EXPORT
    export_dir.mkdir(parents=True, exist_ok=True)
    writes = []
    for t in tasks:
        if t.get("status") != TASK_OPEN:
            continue
        doc_id = t["id"]
        out = export_dir / f"{doc_id}.json"
        # Create-only: do not overwrite member-edited platform tasks.
        if out.exists():
            continue
        doc = {
            "id": doc_id,
            "title": f"اصلاح/ثبت مجدد: {t.get('title')}",
            "desc": (
                f"اقدام لازم: {t.get('required_action')}\n"
                f"گام بعدی: {t.get('next_step')}\n"
                f"نتیجه اصلاح: {t.get('correction_outcome') or '—'}\n"
                f"شناسه شواهد: {t.get('evidence_id')}\n"
                f"ژورنال: {t.get('journal')}\n"
                f"وضعیت مقاله: {t.get('article_status')}\n"
                f"انجام‌دهندهٔ تاریخی: {t.get('original_performer') or '—'}\n"
                f"قانون: اصلاح توسط {CORRECTION_EXECUTOR}؛ به هیچ شخصی assign نمی‌شود."
            ),
            "assignee": "",
            "assignee_name": CORRECTION_EXECUTOR,
            "status": "todo",
            "priority": "high",
            "type": "task",
            "kind": "submit",
            "related_record_id": t.get("article_id"),
            "related_record_type": "article",
            "venue": t.get("article_id"),
            "due": t.get("due") or "",
            "created": t.get("created"),
            "updated": t.get("updated"),
            "source": "articles_correction_tasks",
        }
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        writes.append({"collection": "tasks", "doc_id": doc_id, "file_path": str(out)})
    if writes:
        manifest = {
            "updated": _now(),
            "note": "create-only; apply with ArtifactData set WITHOUT if_version",
            "batches": [writes],
        }
        (export_dir.parent / "articles_correction_tasks_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return writes


def apply_tasks_to_rows(rows: list[dict], tasks: list[dict] | None = None) -> list[dict]:
    if tasks is None:
        tasks = _load(CORRECTION_TASKS, {"tasks": []}).get("tasks") or []
    by_aid = index_tasks_by_article(tasks)
    for row in rows:
        t = by_aid.get(_norm(row.get("id")))
        if not t:
            # Still derive tracking fields without a task (registered / no correction)
            if not row.get("next_action"):
                row["next_action"] = (
                    "پایش پورتال / بدون اقدام اصلاحی"
                    if row.get("article_status") == STATUS_REGISTERED_REVIEW
                    else required_action_for(row)
                )
            if not row.get("action_owner_stage"):
                row["action_owner_stage"] = (
                    f"{_norm(row.get('performer')) or '—'} / {stage_label_for(row) or '—'}"
                )
            if not row.get("evidence_id"):
                row["evidence_id"] = evidence_id_for(row)
            if not row.get("handled"):
                row["handled"] = (
                    "انجام‌شده"
                    if row.get("article_status") == STATUS_REGISTERED_REVIEW and not row.get("pending")
                    else "انجام‌نشده"
                )
            if needs_correction_task(row):
                row["correction_owner"] = CORRECTION_EXECUTOR
            elif not row.get("correction_owner"):
                row["correction_owner"] = ""
            if not row.get("original_performer"):
                row["original_performer"] = _norm(row.get("performer")) or DEFAULT_AUTHOR
            continue
        row["correction_owner"] = CORRECTION_EXECUTOR
        row["original_performer"] = t.get("original_performer") or row.get("performer") or DEFAULT_AUTHOR
        row["correction_task_id"] = t.get("id")
        row["correction_task_status"] = t.get("status")
        row["correction_due"] = t.get("due") or ""
        row["correction_outcome"] = t.get("correction_outcome") or row.get("correction_outcome") or ""
        row["portal_action_exact"] = t.get("portal_action_exact") or row.get("portal_action_exact") or ""
        row["next_action"] = t.get("next_step") or t.get("required_action") or row.get("next_action")
        row["action_owner_stage"] = (
            f"{CORRECTION_EXECUTOR} / {t.get('stage') or stage_label_for(row) or '—'}"
        )
        row["evidence_id"] = t.get("evidence_id") or evidence_id_for(row)
        row["handled"] = HANDLED_FROM_TASK(t)
        # User-registered / do-not-resubmit outcomes must show as under-review,
        # even when the revive path still carries a historical tech-reject label.
        outcome_l = _norm(row.get("correction_outcome")).lower()
        # A closed historical rejection blocks duplicate submission, but is not
        # evidence of registration or review at the rejected journal.
        historical_rejection = t.get("closed_reason") == "historical_rejected_do_not_resubmit"
        if not historical_rejection and ("already registered" in outcome_l or "do not resubmit" in outcome_l):
            row["article_status"] = STATUS_REGISTERED_REVIEW
            row["handled"] = "انجام‌شده"
            if t.get("target_journal"):
                row["journal"] = t.get("target_journal")
            if t.get("reg") and _looks_like_live_reg(t.get("reg")):
                row["reg"] = t.get("reg")
                row["evidence_id"] = t.get("reg")
            row["next_action"] = t.get("next_step") or "پایش پورتال / بدون اقدام اصلاحی — ارسال مجدد نکنید"
            row["journal_url"] = row.get("journal_url") or ""
    return rows


def _looks_like_live_reg(value: str) -> bool:
    """Avoid overwriting evidence with placeholder task regs like BAREKAT-CRMETHODS."""
    v = _norm(value)
    if not v:
        return False
    if v.upper().startswith("USER-REG-"):
        return False
    # Prefer real portal IDs (contain a digit and a hyphen/letter pattern).
    return any(ch.isdigit() for ch in v) and ("-" in v or any(ch.isalpha() for ch in v))
