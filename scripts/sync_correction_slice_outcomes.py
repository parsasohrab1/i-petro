#!/usr/bin/env python3
"""Apply Dec-12 correction-slice outcomes onto i-petro registry JSON.

Reads coordinator-store slice reports and updates:
  data/articles_correction_tasks.json
  data/articles_worklist.json
  data/articles_registration_status.json
  data/articles_revive_queue.json

Correction executor is always AI agent (Cursor). Original performers stay
historical. Never Submit/Withdraw on portals from this script.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
STORE_SLICES = Path(
    "/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/internal/corrections"
)

CORRECTION_EXECUTOR = "AI agent (Cursor)"
RULE = "ai_agent_executes_corrections_original_performer_historical"
TASK_OPEN = "باز"
TASK_DONE = "بسته"

OUTCOME_READY = "ready to register"
OUTCOME_REGISTERED = "already registered / do not resubmit"
OUTCOME_PORTAL = "blocked on portal action"
OUTCOME_DATA = "needs honest data"


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")


def _norm(value) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_slices() -> dict[str, dict]:
    """Map base article id → latest slice row fields."""
    by_id: dict[str, dict] = {}
    for name in ("slice-a.md", "slice-b.md", "slice-c.md", "slice-d.md"):
        path = STORE_SLICES / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("|") or "article id" in line.lower():
                continue
            if re.match(r"^\|[-:\s|]+\|$", line.strip()):
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) < 6:
                continue
            raw_id = cols[0]
            base = re.split(r"\s+[(\u2014\-]", raw_id, maxsplit=1)[0].strip()
            base = base.split("·")[0].strip() if "·" in base and "APEN" not in base else base
            # Keep compound APEN key as-is when present.
            entry = {
                "slice": name,
                "raw_id": raw_id,
                "what_wrong": cols[1],
                "what_changed": cols[2],
                "raw_status": cols[3],
                "target_journal": cols[4],
                "pack_path": cols[5],
                "remaining_gaps": cols[6] if len(cols) > 6 else "",
            }
            by_id[base] = entry
            # Also index bare MS ids inside parentheses aliases: "97649 (ClaimsGuard)"
            m = re.match(r"^([A-Za-z0-9_.\-]+)", raw_id)
            if m:
                by_id[m.group(1)] = entry
    return by_id


def classify_outcome(raw_status: str, gaps: str) -> tuple[str, str, bool]:
    """Return (outcome_bucket, portal_action_exact, close_task)."""
    s = raw_status.lower()
    g = gaps.lower()
    portal_action = ""

    if any(
        k in s
        for k in (
            "registered_do_not_resubmit",
            "registered / do not resubmit",
            "registered_elsewhere",
            "registered_with_editor",
            "under_review_do_not_resubmit",
        )
    ):
        return OUTCOME_REGISTERED, "", True

    if "needs honest data" in s or "needs data" in s:
        return OUTCOME_DATA, "", False

    # Portal-blocked / sent-back / cleanup required
    if any(
        k in s
        for k in (
            "needs portal",
            "needs_portal",
            "pack ready",
            "sent_back",
            "await_user",
            "after withdraw",
            "after incomplete",
        )
    ):
        # Prefer exact action from remaining gaps when present.
        portal_action = _norm(gaps) or _norm(raw_status)
        return OUTCOME_PORTAL, portal_action, False

    if "ready" in s:
        # Ready packs with honest-data gaps still registerable at TRL4.
        if any(
            k in g
            for k in (
                "real his",
                "real claims",
                "needs real",
                "no plant",
                "no field",
                "product repo empty",
                "no new experiments",
            )
        ) and "ready" not in s:
            return OUTCOME_DATA, "", False
        return OUTCOME_READY, "", False

    return _norm(raw_status) or OUTCOME_READY, _norm(gaps), False


def match_slice(article_id: str, slices: dict[str, dict]) -> dict | None:
    if article_id in slices:
        return slices[article_id]
    # Prefix / containment match for aliased ids
    for key, val in slices.items():
        if article_id.lower() == key.lower():
            return val
        if article_id.lower() in key.lower() or key.lower() in article_id.lower():
            return val
    return None


def apply_to_tasks(slices: dict[str, dict]) -> dict:
    path = DATA / "articles_correction_tasks.json"
    payload = _load(path)
    now = _now()
    closed = 0
    updated = 0
    for task in payload.get("tasks") or []:
        aid = _norm(task.get("article_id"))
        # Preserve human assignee as historical performer before overwrite.
        prev_assignee = _norm(task.get("assignee_name"))
        if prev_assignee and prev_assignee != CORRECTION_EXECUTOR:
            task["original_performer"] = prev_assignee
        elif not task.get("original_performer"):
            task["original_performer"] = "Mohammad Parsa Sohrabi"

        task["assignee_name"] = CORRECTION_EXECUTOR
        task["assignee"] = ""
        task["executed_by"] = CORRECTION_EXECUTOR

        hit = match_slice(aid, slices)
        if not hit:
            task["updated"] = now
            updated += 1
            continue

        outcome, portal_action, close = classify_outcome(hit["raw_status"], hit["remaining_gaps"])
        task["correction_outcome"] = outcome
        task["portal_action_exact"] = portal_action
        task["remaining_gaps"] = hit["remaining_gaps"]
        task["target_journal"] = hit["target_journal"]
        task["pack_path"] = hit["pack_path"]
        task["what_changed"] = hit["what_changed"]
        task["slice_source"] = hit["slice"]
        if hit["target_journal"]:
            task["journal"] = hit["target_journal"]
        if outcome == OUTCOME_PORTAL and portal_action:
            task["next_step"] = f"{OUTCOME_PORTAL}: {portal_action}"
            task["required_action"] = "اقدام پورتال (withdraw/delete/decline) سپس اصلاح و ثبت مجدد"
        elif outcome == OUTCOME_REGISTERED:
            task["next_step"] = OUTCOME_REGISTERED
            task["required_action"] = "پایش پورتال / بدون اقدام اصلاحی"
        elif outcome == OUTCOME_DATA:
            task["next_step"] = f"{OUTCOME_DATA} · {hit['remaining_gaps']}"
            task["required_action"] = "ارتقای فنی تا TRL5 و ثبت مجدد"
        else:
            task["next_step"] = (
                f"{OUTCOME_READY} · {hit['target_journal']}"
                + (f" · gaps: {hit['remaining_gaps']}" if hit["remaining_gaps"] else "")
            )
            task["required_action"] = "تکمیل ثبت / ارسال مجدد"

        if close and task.get("status") == TASK_OPEN:
            task["status"] = TASK_DONE
            task["status_en"] = "done"
            task["closed_at"] = now
            task["closed_reason"] = "correction_outcome_registered_do_not_resubmit"
            closed += 1
        task["updated"] = now
        updated += 1

    payload["updated"] = now
    payload["source"] = "correction_slice_sync_dec12"
    payload["rule"] = RULE
    payload["correction_executor"] = CORRECTION_EXECUTOR
    payload["open"] = sum(1 for t in payload["tasks"] if t.get("status") == TASK_OPEN)
    payload["closed"] = sum(1 for t in payload["tasks"] if t.get("status") == TASK_DONE)
    payload["count"] = len(payload["tasks"])
    payload["closed_this_run"] = closed
    payload["updated_this_run"] = updated
    payload["created_this_run"] = 0
    payload["reopened_this_run"] = 0
    payload["created_by_performer"] = {CORRECTION_EXECUTOR: updated}
    payload["slice_sync"] = {
        "slices": ["slice-a.md", "slice-b.md", "slice-c.md", "slice-d.md"],
        "manuscripts_prs": ["#3", "#4", "#5", "#6"],
        "note": "Packs merged on articles-manuscripts main; shared JSON synced here.",
    }
    _save(path, payload)
    return payload


def apply_to_worklist(tasks_payload: dict) -> None:
    path = DATA / "articles_worklist.json"
    wl = _load(path)
    now = _now()
    by_aid = {t["article_id"]: t for t in tasks_payload.get("tasks") or []}
    wl["updated"] = now
    wl["correction_executor"] = CORRECTION_EXECUTOR
    wl["correction_tasks"] = tasks_payload.get("tasks") or []
    wl["correction_tasks_updated"] = now
    wl["mode_note"] = (
        "Dec-12 AI-agent corrections executed; packs ready on articles-manuscripts. "
        "Correction owner is AI agent (Cursor). Portal Submit/Withdraw still user-gated."
    )
    for item in wl.get("queue") or []:
        aid = _norm(item.get("id"))
        # Map jimh-* queue ids to 976xx task ids
        candidates = [aid]
        if aid.startswith("jimh-"):
            candidates.append(aid.replace("jimh-", ""))
        if aid == "ai-mdpi-inventory":
            candidates.append("ai-4753624")
        t = None
        for c in candidates:
            if c in by_aid:
                t = by_aid[c]
                break
            for k, v in by_aid.items():
                if c.lower() in k.lower() or k.lower() in c.lower():
                    t = v
                    break
            if t:
                break
        if not t:
            continue
        item["correction_task_id"] = t.get("id")
        item["correction_task_status"] = t.get("status")
        item["correction_executor"] = CORRECTION_EXECUTOR
        item["original_performer"] = t.get("original_performer")
        item["correction_outcome"] = t.get("correction_outcome")
        item["correction_required_action"] = t.get("required_action")
        item["host"] = t.get("target_journal") or item.get("host")
        item["note"] = (
            f"AI agent correction: {t.get('correction_outcome') or '—'}; "
            f"{t.get('next_step') or ''}"
        ).strip()
        # Clear person assignment for correction queue items that were MPS.
        if item.get("assignee") == "Mohammad Parsa Sohrabi":
            item["assignee"] = ""
        if t.get("correction_outcome") == OUTCOME_REGISTERED:
            item["status"] = "registered"
            item["action"] = "already_submitted_do_not_resubmit"
        elif t.get("correction_outcome") == OUTCOME_READY:
            item["status"] = "ready_to_register"
            item["action"] = "register_host_journal_when_user_ready"
        elif t.get("correction_outcome") == OUTCOME_PORTAL:
            item["status"] = "blocked_portal"
            item["action"] = "user_portal_action_required"
        elif t.get("correction_outcome") == OUTCOME_DATA:
            item["status"] = "needs_honest_data"
            item["action"] = "needs_honest_data_before_or_with_register"
    _save(path, wl)


def apply_to_registration(slices: dict[str, dict], tasks_payload: dict) -> None:
    path = DATA / "articles_registration_status.json"
    reg = _load(path)
    now = _now()
    reg["updated"] = now
    reg["correction_executor"] = CORRECTION_EXECUTOR
    do_not = []
    ready = []
    portal_blocked = []
    for t in tasks_payload.get("tasks") or []:
        outcome = t.get("correction_outcome")
        entry = {
            "article_id": t.get("article_id"),
            "reg": t.get("reg"),
            "journal": t.get("target_journal") or t.get("journal"),
            "outcome": outcome,
            "pack_path": t.get("pack_path"),
            "portal_action_exact": t.get("portal_action_exact") or "",
            "remaining_gaps": t.get("remaining_gaps") or "",
            "executed_by": CORRECTION_EXECUTOR,
        }
        if outcome == OUTCOME_REGISTERED:
            do_not.append(entry)
        elif outcome == OUTCOME_READY:
            ready.append(entry)
        elif outcome == OUTCOME_PORTAL:
            portal_blocked.append(entry)
    reg["correction_sync_dec12"] = {
        "do_not_resubmit": do_not,
        "ready_to_register": ready,
        "blocked_on_portal": portal_blocked,
        "needs_honest_data": [
            {
                "article_id": t.get("article_id"),
                "gaps": t.get("remaining_gaps"),
                "journal": t.get("target_journal") or t.get("journal"),
            }
            for t in tasks_payload.get("tasks") or []
            if t.get("correction_outcome") == OUTCOME_DATA
        ],
        "manuscripts_prs_merged": ["#3", "#4", "#5", "#6"],
    }
    # Append note on report_fa
    note = (
        "\n\n[Dec-12 Asia/Tehran] AI-agent corrections synced from slices A–D. "
        f"Executor={CORRECTION_EXECUTOR}. "
        f"Ready={len(ready)} · Do-not-resubmit={len(do_not)} · Portal-blocked={len(portal_blocked)}. "
        "No portal Submit. ControlTune JPC draft untouched for final Submit."
    )
    reg["report_fa"] = (reg.get("report_fa") or "") + note
    _save(path, reg)


def apply_to_revive(tasks_payload: dict) -> None:
    path = DATA / "articles_revive_queue.json"
    rv = _load(path)
    now = _now()
    rv["updated"] = now
    rv["correction_executor"] = CORRECTION_EXECUTOR
    # Annotate revive_queue items with outcomes when ids match.
    by_aid = {t["article_id"]: t for t in tasks_payload.get("tasks") or []}
    for item in rv.get("revive_queue") or []:
        aid = _norm(item.get("id") or item.get("article_id") or item.get("product"))
        t = by_aid.get(aid)
        if not t:
            for k, v in by_aid.items():
                if aid and (aid.lower() in k.lower() or k.lower() in aid.lower()):
                    t = v
                    break
        if not t:
            continue
        item["correction_outcome"] = t.get("correction_outcome")
        item["correction_executor"] = CORRECTION_EXECUTOR
        item["target_journal"] = t.get("target_journal") or item.get("host") or item.get("journal")
        item["pack_path"] = t.get("pack_path")
        if t.get("portal_action_exact"):
            item["user_must"] = t.get("portal_action_exact")
    rv["correction_outcomes_dec12"] = {
        "source": "internal/corrections/slice-a..d.md",
        "executor": CORRECTION_EXECUTOR,
        "open_tasks": tasks_payload.get("open"),
        "closed_tasks": tasks_payload.get("closed"),
    }
    # Keep mutate list; annotate remaining user actions from open portal-blocked tasks.
    remaining = []
    for t in tasks_payload.get("tasks") or []:
        if t.get("correction_outcome") != OUTCOME_PORTAL:
            continue
        remaining.append(
            {
                "article_id": t.get("article_id"),
                "action": t.get("portal_action_exact") or t.get("next_step"),
                "journal": t.get("target_journal") or t.get("journal"),
                "pack_path": t.get("pack_path"),
            }
        )
    rv["remaining_portal_actions_after_correction_sync"] = remaining
    _save(path, rv)


def main() -> None:
    slices = parse_slices()
    print(f"parsed slice rows: {len(slices)}")
    tasks = apply_to_tasks(slices)
    apply_to_worklist(tasks)
    apply_to_registration(slices, tasks)
    apply_to_revive(tasks)
    print(
        json.dumps(
            {
                "open": tasks["open"],
                "closed": tasks["closed"],
                "executor": CORRECTION_EXECUTOR,
                "outcomes": {
                    o: sum(
                        1
                        for t in tasks["tasks"]
                        if t.get("correction_outcome") == o
                    )
                    for o in (OUTCOME_READY, OUTCOME_REGISTERED, OUTCOME_PORTAL, OUTCOME_DATA)
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
