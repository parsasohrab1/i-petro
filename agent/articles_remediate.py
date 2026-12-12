"""Remediation / revival planning for rejected articles.

Revival paths registered in the queue (Persian labels for Parsa):
  1) scientific_upgrade_trl5 — «افزایش دانش فنی تا TRL5 و ثبت جدید»
  2) journal_change — «تغییر ژورنال» (suggested journal + reason)

Packs go to articles-manuscripts via branch+PR — never auto-submitted to a portal.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .config import DATA_DIR, ROOT

PRODUCT_MAP = DATA_DIR / "articles_product_repo_map.json"
POLICY = DATA_DIR / "articles_reject_remediation_policy.json"
QUEUE_OUT = DATA_DIR / "articles_remediation_queue.json"

NEED_REMEDIATE_ACTIONS = frozenset({
    "update_content_from_product_repo_then_new_submission",
    "scientific_upgrade",
    "journal_change",
    "handle_delay",
    "fix_then_reregister",
    "rewrite_from_product",
})

NEED_KEYWORDS = (
    "delay",
    "journal change",
    "scientific",
    "upgrade",
    "trl",
    "rewrite",
    "from product",
    "host journal",
    "pending_register",
    "fixing",
)

REVIVAL_LABELS_FA = {
    "scientific_upgrade_trl5": "افزایش دانش فنی تا TRL5 و ثبت جدید",
    "journal_change": "تغییر ژورنال",
}


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")


def load_product_map() -> dict:
    if PRODUCT_MAP.exists():
        return json.loads(PRODUCT_MAP.read_text(encoding="utf-8"))
    return {"by_product_key": {}, "by_folder": {}, "manuscripts_repo": "https://github.com/parsasohrab1/articles-manuscripts"}


def load_policy() -> dict:
    if POLICY.exists():
        return json.loads(POLICY.read_text(encoding="utf-8"))
    return {}


def resolve_repo(item: dict, product_map: dict | None = None) -> dict:
    product_map = product_map or load_product_map()
    folder = item.get("product") or item.get("product_folder") or item.get("product_key")
    key = item.get("product_key")
    by_key = product_map.get("by_product_key") or {}
    by_folder = product_map.get("by_folder") or {}
    if key and key in by_key:
        info = by_key[key]
        return {
            "product_key": key,
            "product_folder": folder,
            "repo_url": info.get("repo_url"),
            "product_name": info.get("product_name"),
            "source": "by_product_key",
        }
    if folder and folder in by_folder:
        info = by_folder[folder]
        return {
            "product_key": info.get("product_key") or key,
            "product_folder": folder,
            "repo_url": info.get("repo_url"),
            "product_name": info.get("product_name"),
            "source": "by_folder",
            "note": info.get("note"),
        }
    if folder:
        return {
            "product_key": key,
            "product_folder": folder,
            "repo_url": f"https://github.com/parsasohrab1/{folder}",
            "source": "guessed_owner_repo",
            "guessed": True,
        }
    return {
        "product_key": key,
        "product_folder": folder,
        "repo_url": product_map.get("manuscripts_repo"),
        "source": "manuscripts_fallback",
    }


def needs_remediation(item: dict) -> tuple[bool, str]:
    action = (item.get("action") or "").strip()
    status = (item.get("status") or "").strip()
    note = (item.get("note") or item.get("reason") or "").lower()
    if item.get("force_trl5") or item.get("revival_path"):
        return True, item.get("revival_path") or "force_trl5"
    if action in NEED_REMEDIATE_ACTIONS:
        return True, action
    if status in {
        "pending_register", "fixing", "needs_upgrade", "needs_journal_change",
        "delay", "rejected_needs_remediation",
    }:
        return True, status
    for kw in NEED_KEYWORDS:
        if kw in action.lower() or kw in note or kw in status.lower():
            return True, kw
    themes = item.get("remediation_themes") or []
    if themes and status not in {"registered", "done", "already_submitted_do_not_resubmit"}:
        if action not in {"already_submitted_do_not_resubmit", "do_not_autosubmit"}:
            return True, "remediation_themes"
    return False, ""


def classify_need(item: dict, reason: str) -> str:
    blob = " ".join([
        reason,
        item.get("action") or "",
        item.get("status") or "",
        item.get("note") or "",
        " ".join(item.get("remediation_themes") or []),
    ]).lower()
    if "delay" in blob:
        return "handle_delay"
    if "journal" in blob and ("change" in blob or "host" in blob or "transfer" in blob or "scope" in blob):
        return "journal_change"
    if any(t in blob for t in ("scientific", "upgrade", "novelty", "significance", "trl", "rewrite", "originality")):
        return "scientific_upgrade"
    if "update_content_from_product_repo" in blob or "rewrite" in blob:
        return "scientific_upgrade"
    return "scientific_upgrade"


def classify_revival_path(item: dict, mail: Optional[dict] = None) -> dict:
    """Decide revival path from reject reason / email / explicit fields.

    Returns:
      kind: scientific_upgrade_trl5 | journal_change
      label_fa: Persian label for the queue
      reject_reason: short text from email/item
      suggested_journal: host journal when journal_change
      reason: why this path was chosen
    """
    mail = mail or {}
    explicit = (item.get("revival_path") or item.get("path") or "").strip().lower()
    audit_path = (item.get("audit_revive_path") or "").strip().lower()
    # Prefer audit_revive_path; only fall back to action when it looks like a revive path.
    action = (item.get("action") or "").strip().lower()
    if not audit_path and any(
        token in action
        for token in ("change_journal", "technical_upgrade", "scientific", "trl5", "journal_change")
    ):
        audit_path = action
    reject_reason = (
        item.get("reject_reason")
        or mail.get("reject_reason")
        or item.get("reason")
        or item.get("verbatim")
        or mail.get("note")
        or ""
    )
    reject_reason = re.sub(r"\s+", " ", str(reject_reason)).strip()[:500]
    suggested = (
        item.get("suggested_journal")
        or item.get("host")
        or item.get("host_strategy")
        or ""
    )
    blob = " ".join([
        explicit,
        audit_path,
        reject_reason,
        item.get("status") or "",
        item.get("note") or "",
        " ".join(item.get("remediation_themes") or []),
        mail.get("stage") or "",
    ]).lower()

    scope_signals = (
        "out of scope", "does not fit", "outside the scope", "not within the scope",
        "scope", "wrong journal", "journal change", "change_journal", "host journal",
        "unsuitable for this journal",
    )
    science_signals = (
        "novelty", "originality", "overlap", "scientific", "significance", "appeal",
        "trl", "methods", "validation", "insufficient", "rewrite", "upgrade", "technical_upgrade",
    )

    also_trl5 = "technical_upgrade" in audit_path or (
        "technical_upgrade" in blob and "change_journal" not in audit_path
    )
    if "technical_upgrade" in audit_path:
        also_trl5 = True

    if explicit in {"monitor", "none_monitor"} or audit_path.startswith("none_monitor"):
        kind = "scientific_upgrade_trl5"  # unused when track_mode=monitor
        also_trl5 = False
    elif explicit in {
        "complete_portal_then_monitor",
        "user_decision_complete_or_abandon_transfer",
        "portal_cleanup",
    } or audit_path in {
        "complete_portal_then_monitor",
        "user_decision_complete_or_abandon_transfer",
        "portal_cleanup",
    }:
        kind = "journal_change" if "transfer" in audit_path or "transfer" in explicit else "scientific_upgrade_trl5"
        also_trl5 = False
    elif explicit in {"journal_change", "change_journal", "تغییر ژورنال"} or "change_journal" in audit_path:
        kind = "journal_change"
    elif explicit in {"scientific_upgrade_trl5", "trl5", "scientific_upgrade", "افزایش دانش فنی تا trl5 و ثبت جدید"}:
        kind = "scientific_upgrade_trl5"
    elif "technical_upgrade" in audit_path:
        kind = "scientific_upgrade_trl5"
    elif any(s in blob for s in scope_signals) and not any(s in blob for s in ("novelty", "originality", "overlap")):
        kind = "journal_change"
    elif any(s in blob for s in science_signals):
        kind = "scientific_upgrade_trl5"
    elif suggested and ("host" in blob or "journal" in blob or "change_journal" in explicit):
        kind = "journal_change"
    else:
        # Default for rejected articles: raise technical readiness then re-register
        kind = "scientific_upgrade_trl5"

    if kind == "journal_change" and also_trl5:
        reason = "Venue mismatch plus scientific upgrade → TRL5 extracts then new host journal."
        label = "تغییر ژورنال + افزایش دانش فنی تا TRL5 و ثبت جدید"
    else:
        reason = {
            "scientific_upgrade_trl5": "Reject themes need stronger methods/validation/data/code → TRL5 then new submission.",
            "journal_change": "Reject themes point to venue/scope mismatch → retarget suggested host journal.",
        }[kind]
        label = REVIVAL_LABELS_FA[kind]

    return {
        "kind": kind,
        "label_fa": label,
        "reject_reason": reject_reason,
        "suggested_journal": suggested or "",
        "also_trl5": bool(also_trl5 or kind == "scientific_upgrade_trl5"),
        "audit_revive_path": audit_path or None,
        "user_must": item.get("user_must") or "",
        "reason": reason,
    }


def trl5_checklist(item_need: str, policy: dict | None = None) -> dict:
    policy = policy or load_policy()
    return {
        "target_trl": 5,
        "meaning_fa": "اعتبارسنجی در محیط مرتبط (داده/کد واقعی محصول، نه فقط سینتتیک)",
        "kind": item_need,
        "extract": [
            {"id": "methods", "required": True, "from": "product repo docs + src", "into": "Methods section"},
            {"id": "validation", "required": True, "from": "tests / evaluation / TRL.md", "into": "Results + validation claims"},
            {"id": "data", "required": True, "from": "real or public datasets cited by product", "into": "Data availability + figures"},
            {"id": "code", "required": True, "from": "reproducible CLI/tests", "into": "Reproducibility appendix / supplement"},
        ],
        "figures_per_article": policy.get("figures_per_article") or {"min": 5, "max": 7},
        "policy_required_steps": policy.get("required_steps") or [],
        "policy_never": policy.get("never") or [],
        "auto_submit": False,
        "user_must_approve_portal": True,
    }


def build_job(
    item: dict,
    *,
    reason: str,
    product_map: dict | None = None,
    policy: dict | None = None,
    mail: Optional[dict] = None,
) -> dict:
    kind = classify_need(item, reason)
    revival = classify_revival_path(item, mail)
    # Align legacy kind with revival path
    if revival["kind"] == "journal_change":
        kind = "journal_change"
    elif revival["kind"] == "scientific_upgrade_trl5":
        kind = "scientific_upgrade"
    repo = resolve_repo(item, product_map)
    art_id = item.get("id") or item.get("reg") or item.get("product") or "unknown"
    manuscripts = (product_map or load_product_map()).get("manuscripts_repo")
    return {
        "id": f"remediate-{art_id}",
        "article_id": art_id,
        "kind": kind,
        "trigger": reason,
        "status": "queued",
        "created": _now(),
        "revival_path": revival,
        "product": repo,
        "trl5": trl5_checklist(kind, policy),
        "manuscripts": {
            "repo": manuscripts,
            "branch_suggestion": f"cursor/rereg-{art_id}-trl5",
            "pack_dir_suggestion": f"submission-archive/rereg-from-scratch/{art_id}/",
            "open_pr": True,
            "auto_merge": False,
        },
        "portal": {
            "url": item.get("portal") or item.get("host"),
            "auto_submit": False,
            "auto_withdraw": False,
            "auto_approve": False,
        },
        "source_item": {
            "status": item.get("status"),
            "action": item.get("action"),
            "reg": item.get("reg"),
            "host": item.get("host"),
            "rejected_from": item.get("rejected_from"),
            "reject_reason": revival.get("reject_reason"),
        },
    }


def collect_jobs(
    worklist: dict,
    reason_map: dict | None = None,
    product_map: dict | None = None,
    *,
    force_items: Optional[list] = None,
    email_by_reg: Optional[dict] = None,
) -> list[dict]:
    product_map = product_map or load_product_map()
    policy = load_policy()
    email_by_reg = email_by_reg or {}
    jobs = []
    seen = set()

    def _add(item: dict, why: str):
        reg = item.get("reg")
        mail = email_by_reg.get(reg) if reg else None
        job = build_job(item, reason=why, product_map=product_map, policy=policy, mail=mail)
        if job["id"] in seen:
            return
        seen.add(job["id"])
        jobs.append(job)

    for item in force_items or []:
        ok, why = needs_remediation({**item, "force_trl5": item.get("force_trl5", True)})
        if ok:
            _add(item, why or "revival_queue")

    for item in worklist.get("queue") or []:
        ok, why = needs_remediation(item)
        if not ok:
            continue
        action = item.get("action") or ""
        if action in {"already_submitted_do_not_resubmit", "do_not_autosubmit"} and "upgrade" not in why:
            continue
        _add(item, why)

    open_reason_statuses = {
        "",  # open rejects in articles_reject_reason_map often leave status empty
        "pending_register", "fixing", "needs_upgrade", "needs_journal_change",
        "delay", "rejected_needs_remediation", "open", "rejected",
    }
    done_reason_statuses = {
        "remediated_ms_ready", "done", "registered", "abandoned", "closed",
        "already_submitted_do_not_resubmit",
    }
    for item in (reason_map or {}).get("items") or []:
        status = (item.get("status") or "").strip()
        if not item.get("force_trl5"):
            if status in done_reason_statuses:
                continue
            if status not in open_reason_statuses and status:
                # Unknown non-empty status: still queue if themes/verbatim present.
                if not (item.get("remediation_themes") or item.get("verbatim") or item.get("reject_reason")):
                    continue
        why = status or "reject_reason_map"
        _add(
            {
                **item,
                "id": item.get("product_folder") or item.get("reg") or item.get("no"),
                "product": item.get("product_folder"),
                "reject_reason": item.get("reject_reason") or item.get("verbatim") or item.get("reason_fa") or "",
                "suggested_journal": item.get("host") or item.get("host_strategy") or "",
            },
            why,
        )
    return jobs


def save_queue(jobs: list[dict], path: Path | None = None) -> Path:
    path = path or QUEUE_OUT
    payload = {
        "updated": _now(),
        "count": len(jobs),
        "rule": (
            "Packs go to articles-manuscripts via branch+PR. Never auto-submit/withdraw/approve in portals. "
            "Revival paths: scientific_upgrade_trl5 («افزایش دانش فنی تا TRL5 و ثبت جدید») "
            "or journal_change («تغییر ژورنال»)."
        ),
        "jobs": jobs,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")
    return path


def render_pack_stub(job: dict, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    revival = job.get("revival_path") or {}
    meta = {
        "article_id": job["article_id"],
        "kind": job["kind"],
        "revival_path": revival,
        "product_repo": job["product"].get("repo_url"),
        "target_trl": 5,
        "extract": job["trl5"]["extract"],
        "auto_submit": False,
        "created": _now(),
    }
    (dest_dir / "REMEDIATION_PLAN.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    readme = dest_dir / "README.md"
    readme.write_text(
        "# Resubmission pack (stub)\n\n"
        f"- Article: `{job['article_id']}`\n"
        f"- Revival: {revival.get('label_fa') or job['kind']}\n"
        f"- Reject reason: {revival.get('reject_reason') or '—'}\n"
        f"- Suggested journal: {revival.get('suggested_journal') or '—'}\n"
        f"- Product repo: {job['product'].get('repo_url')}\n"
        f"- Target: TRL 5 extracts (methods, validation, data, code)\n"
        "- **Do not** submit/withdraw/approve on the journal portal from automation.\n"
        "- Open a PR on articles-manuscripts; a human completes portal upload after review.\n",
        encoding="utf-8",
    )
    return dest_dir
