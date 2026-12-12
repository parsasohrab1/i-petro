"""Remediation planning for rejected articles: delays, journal change, scientific upgrade.

When an article needs more than a status refresh, map it to its product repo, plan a TRL-5
advance, and list the technical extracts the target journal needs (methods, validation,
data/code). Resubmission packs are prepared for articles-manuscripts on a branch + PR —
never auto-submitted to a journal portal.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DATA_DIR, ROOT

PRODUCT_MAP = DATA_DIR / "articles_product_repo_map.json"
POLICY = DATA_DIR / "articles_reject_remediation_policy.json"
QUEUE_OUT = DATA_DIR / "articles_remediation_queue.json"

# Worklist / note signals that mean the article needs product-repo remediation.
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
    if action in NEED_REMEDIATE_ACTIONS:
        return True, action
    if status in {"pending_register", "fixing", "needs_upgrade", "needs_journal_change", "delay"}:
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
    if "journal" in blob and ("change" in blob or "host" in blob or "transfer" in blob):
        return "journal_change"
    if any(t in blob for t in ("scientific", "upgrade", "novelty", "significance", "trl", "rewrite")):
        return "scientific_upgrade"
    if "update_content_from_product_repo" in blob or "rewrite" in blob:
        return "scientific_upgrade"
    return "scientific_upgrade"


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


def build_job(item: dict, *, reason: str, product_map: dict | None = None, policy: dict | None = None) -> dict:
    kind = classify_need(item, reason)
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
        },
    }


def collect_jobs(worklist: dict, reason_map: dict | None = None, product_map: dict | None = None) -> list[dict]:
    product_map = product_map or load_product_map()
    policy = load_policy()
    jobs = []
    seen = set()
    for item in worklist.get("queue") or []:
        ok, why = needs_remediation(item)
        if not ok:
            continue
        # Skip items already registered / do-not-resubmit unless explicitly upgrade-flagged
        action = item.get("action") or ""
        if action in {"already_submitted_do_not_resubmit", "do_not_autosubmit"} and "upgrade" not in why:
            continue
        job = build_job(item, reason=why, product_map=product_map, policy=policy)
        if job["id"] in seen:
            continue
        seen.add(job["id"])
        jobs.append(job)
    # Reason-map is historical evidence. Only enqueue when explicitly still open
    # (or force_trl5). Live work comes from the worklist above.
    open_reason_statuses = {
        "pending_register", "fixing", "needs_upgrade", "needs_journal_change",
        "delay", "rejected_needs_remediation", "open",
    }
    for item in (reason_map or {}).get("items") or []:
        status = (item.get("status") or "").strip()
        if not item.get("force_trl5") and status not in open_reason_statuses:
            continue
        why = status or "force_trl5"
        job = build_job(
            {
                **item,
                "id": item.get("product_folder") or item.get("reg") or item.get("no"),
                "product": item.get("product_folder"),
            },
            reason=why,
            product_map=product_map,
            policy=policy,
        )
        if job["id"] in seen:
            continue
        seen.add(job["id"])
        jobs.append(job)
    return jobs


def save_queue(jobs: list[dict], path: Path | None = None) -> Path:
    path = path or QUEUE_OUT
    payload = {
        "updated": _now(),
        "count": len(jobs),
        "rule": "Packs go to articles-manuscripts via branch+PR. Never auto-submit/withdraw/approve in portals.",
        "jobs": jobs,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")
    return path


def render_pack_stub(job: dict, dest_dir: Path) -> Path:
    """Write a non-secret remediation stub the manuscripts PR can start from."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "article_id": job["article_id"],
        "kind": job["kind"],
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
        f"- Need: `{job['kind']}`\n"
        f"- Product repo: {job['product'].get('repo_url')}\n"
        f"- Target: TRL 5 extracts (methods, validation, data, code)\n"
        "- **Do not** submit/withdraw/approve on the journal portal from automation.\n"
        "- Open a PR on articles-manuscripts; a human completes portal upload after review.\n",
        encoding="utf-8",
    )
    return dest_dir
