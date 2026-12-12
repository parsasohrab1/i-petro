#!/usr/bin/env python3
"""Mark 10 packs the user registered on 2026-12-12 as registered_do_not_resubmit.

Gmail MCP confirmation IDs are attached when found. No portal Submit/Withdraw.
Correction executor remains AI agent (Cursor).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEHRAN = ZoneInfo("Asia/Tehran")
NOW_TEHRAN = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M Asia/Tehran")
NOW_ISO = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")
NOTE_FA = "ثبت توسط کاربر 2026-12-12"
OUTCOME = "already registered / do not resubmit"
STATUS_REG = "registered_do_not_resubmit"
CORRECTION_EXECUTOR = "AI agent (Cursor)"

# slug → article_ids / packs / actual host from Gmail when known
USER_REGISTERED = [
    {
        "slug": "ward-census",
        "article_ids": ["ward-census-advei"],
        "pack": "ward-census-upload/برای-ثبت",
        "journal": "BMC Health Services Research",
        "portal": "https://www.editorialmanager.com/bmchess/",
        "reg": None,  # no Gmail confirmation ID found
        "title": "A Data-Driven Seven-Day Ward Census Forecast and Discharge Candidate Recommender for Hospital Bed Capacity Management",
    },
    {
        "slug": "tumour",
        "article_ids": ["tumour-conformal-advei"],
        "pack": "tumour-upload/برای-ثبت",
        "journal": "Briefings in Bioinformatics",
        "portal": "https://mc.manuscriptcentral.com/bib/",
        "reg": "BIB-26-3308",
        "title": "Class-Conditional Conformal Sets Can Hide Unseen Tumour Types: A Leave-One-Type-Out Study on Pan-Cancer RNA-Seq",
    },
    {
        "slug": "persian-discharge",
        "article_ids": ["persian-discharge-jbi"],
        "pack": "persian-discharge-upload/برای-ثبت",
        # User registered at CMPB (Gmail), not the pack's IJMI target.
        "journal": "Computer Methods and Programs in Biomedicine",
        "portal": "https://www.editorialmanager.com/cmpb/",
        "reg": "CMPB-D-26-10836",
        "title": "A Lightweight Clinical Natural Language Processing Pipeline for Persian-Language Discharge Summaries with ICD-10 Code Suggestion and Human-Review Flagging",
    },
    {
        "slug": "barekat-genomics",
        "article_ids": ["barekat-crmethods", "CR-METHODS-D-26-00833", "barekat-genomics-crmeth"],
        "pack": "barekat-genomics-upload/برای-ثبت",
        "journal": "BMC Genomics",
        "portal": "https://www.editorialmanager.com/bmcgeno/",
        "reg": None,
        "title": "barekat-Genomics: An Integrated Genomic and Pharmacogenomic Analysis Platform",
    },
    {
        "slug": "gridguard",
        "article_ids": ["gridguard", "ADVEI-D-26-13970"],
        "pack": "gridguard-upload/برای-ثبت",
        "journal": "IEEE Access",
        "portal": "https://mc.manuscriptcentral.com/ieee-access",
        "reg": None,
        "title": "Class-Conditional Reliability of Conformal Abstention for Power-Grid Stability Screening under Covariate Shift",
    },
    {
        "slug": "claimsguard",
        "article_ids": ["97649", "jimh-97649"],
        "pack": "claimsguard-upload/برای-ثبت",
        # User registered at JBI (Gmail), not pack's JMS target.
        "journal": "Journal of Biomedical Informatics",
        "portal": "https://www.editorialmanager.com/jbi/",
        "reg": "JBI-26-4826",
        "title": "ClaimsGuard: Explainable Anomaly Detection in Health Insurance Claim Documents Using Three Statistical Signals on Synthetic Data",
    },
    {
        "slug": "smart-triage",
        "article_ids": ["97653", "jimh-97653"],
        "pack": "smart-triage-upload/برای-ثبت",
        # User registered at IJMI (Gmail), not pack's JMIR target.
        "journal": "International Journal of Medical Informatics",
        "portal": "https://www.editorialmanager.com/ijmedinf/",
        "reg": "IJMEDI-D-26-07707",
        "title": "smart-triage-JMIRMedInform",
    },
    {
        "slug": "hai-sentinel",
        "article_ids": ["97690", "jimh-97690"],
        "pack": "hai-sentinel-upload/برای-ثبت",
        # User registered at IJID (Gmail); MS number not yet assigned in confirmation.
        "journal": "International Journal of Infectious Diseases",
        "portal": "https://www.editorialmanager.com/theijid/",
        "reg": None,
        "title": "Windowed Poisson Scan Statistics and Wilson-Interval Antibiograms for Early Warning of Hospital-Acquired Infection Clusters",
        "reg_note": "Gmail: submission received at IJID; manuscript number pending",
    },
    {
        "slug": "ilift",
        "article_ids": ["ilift-3w-geoen"],
        "pack": "ilift-upload/برای-ثبت",
        "journal": "Journal of Petroleum Science and Engineering",
        "portal": "https://www.editorialmanager.com/petrol/",
        "reg": "GEOEN47914",
        "title": "When High Recall Means No Detection: Conformal Alarm Thresholds for Oil-Well Fault Detection on Real Petrobras 3W Data",
    },
    {
        "slug": "mrna",
        "article_ids": ["mrna-delivery-advei"],
        "pack": "mrna-upload/برای-ثبت",
        "journal": "Journal of Controlled Release",
        "portal": "https://www.editorialmanager.com/jconrel/",
        "reg": "COREL-D-26-07813",
        "title": "Polymer-Engineered Delivery Systems for mRNA Therapeutics: Design, Characterization, and Biomedical Application",
    },
]

# jimh-batch partially covered — close when all four children registered; pgx remains ready
JIMH_REGISTERED = {"97649", "97653", "97690"}
JIMH_REMAINING = {"97692"}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")


def _norm(v) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()


def _id_match(aid: str, targets: set[str]) -> bool:
    a = _norm(aid).lower()
    for t in targets:
        tl = t.lower()
        if a == tl or a.startswith(tl) or tl.startswith(a) or tl in a or a in tl:
            return True
    return False


def all_target_ids() -> set[str]:
    ids: set[str] = set()
    for e in USER_REGISTERED:
        ids.update(e["article_ids"])
        ids.add(e["slug"])
    return ids


def apply_correction_tasks() -> dict:
    path = DATA / "articles_correction_tasks.json"
    payload = _load(path)
    targets = all_target_ids()
    closed = 0
    for t in payload.get("tasks") or []:
        aid = _norm(t.get("article_id"))
        if not _id_match(aid, targets):
            # Partial jimh-batch: annotate but keep open for pgx
            if aid.lower() == "jimh-batch":
                t["note"] = (
                    f"{NOTE_FA}: claimsguard/smart-triage/hai-sentinel registered; "
                    "pgx-jimh still ready to register"
                )
                t["correction_outcome"] = "ready to register"
                t["remaining_gaps"] = "PGx panel still needs registration at Journal of Medical Systems"
                t["next_step"] = "ready to register · Journal of Medical Systems (pgx only)"
            continue
        t["status"] = "بسته"
        t["correction_outcome"] = OUTCOME
        t["correction_executor"] = CORRECTION_EXECUTOR
        t["required_action"] = "already_submitted_do_not_resubmit"
        t["next_step"] = f"{OUTCOME} · {NOTE_FA}"
        t["portal_action_exact"] = ""
        # Attach matching reg/journal from USER_REGISTERED
        for e in USER_REGISTERED:
            if _id_match(aid, set(e["article_ids"]) | {e["slug"]}):
                if e.get("reg"):
                    t["reg"] = e["reg"]
                    t["evidence_id"] = e["reg"]
                t["target_journal"] = e["journal"]
                t["pack_path"] = f"`/workspace/{e['pack']}`"
                t["remaining_gaps"] = NOTE_FA + (
                    f" · {e['reg_note']}" if e.get("reg_note") else ""
                )
                break
        t["closed_at"] = NOW_ISO
        t["closed_reason"] = NOTE_FA
        closed += 1

    open_n = sum(1 for t in payload["tasks"] if t.get("status") == "باز")
    closed_n = sum(1 for t in payload["tasks"] if t.get("status") == "بسته")
    payload["updated"] = NOW_ISO
    payload["open"] = open_n
    payload["closed"] = closed_n
    payload["correction_executor"] = CORRECTION_EXECUTOR
    payload["user_registered_10_dec12"] = {
        "note": NOTE_FA,
        "closed_this_pass": closed,
        "slugs": [e["slug"] for e in USER_REGISTERED],
        "gmail_regs": {e["slug"]: e.get("reg") for e in USER_REGISTERED},
    }
    _save(path, payload)
    return payload


def apply_worklist() -> None:
    path = DATA / "articles_worklist.json"
    wl = _load(path)
    targets = all_target_ids()
    wl["updated"] = NOW_ISO
    wl["mode_note"] = (
        f"{NOTE_FA}. Ten packs marked registered_do_not_resubmit. "
        "Correction owner remains AI agent (Cursor). Portal Submit/Withdraw still user-gated."
    )
    for item in wl.get("queue") or []:
        aid = _norm(item.get("id"))
        if not _id_match(aid, targets):
            continue
        item["status"] = "registered"
        item["action"] = "already_submitted_do_not_resubmit"
        item["correction_outcome"] = OUTCOME
        item["correction_executor"] = CORRECTION_EXECUTOR
        item["assignee"] = ""
        for e in USER_REGISTERED:
            if _id_match(aid, set(e["article_ids"]) | {e["slug"]}):
                item["host"] = e["journal"]
                if e.get("reg"):
                    item["reg"] = e["reg"]
                item["note"] = f"{NOTE_FA}" + (f" · {e['reg']}" if e.get("reg") else "")
                break
    # barekat queue id
    for item in wl.get("queue") or []:
        if _norm(item.get("id")).lower() in {"barekat-genomics-crmeth", "barekat-crmethods"}:
            item["status"] = "registered"
            item["action"] = "already_submitted_do_not_resubmit"
            item["correction_outcome"] = OUTCOME
            item["note"] = NOTE_FA
    _save(path, wl)


def apply_registration() -> None:
    path = DATA / "articles_registration_status.json"
    reg = _load(path)
    reg["updated"] = NOW_ISO
    registered = reg.setdefault("registered", [])
    existing_ids = {_norm(r.get("id")).upper() for r in registered if r.get("id")}

    for e in USER_REGISTERED:
        entry = {
            "id": e.get("reg") or f"USER-REG-{e['slug'].upper()}-2026-12-12",
            "journal": e["journal"],
            "pack": e["pack"],
            "title": e["title"],
            "submitted_local": "2026-12-12",
            "status": STATUS_REG,
            "note": NOTE_FA + (f" · {e['reg_note']}" if e.get("reg_note") else ""),
            "gmail_confirmed": bool(e.get("reg")),
            "slug": e["slug"],
            "portal": e["portal"],
        }
        rid = _norm(entry["id"]).upper()
        # Replace prior placeholder / update matching slug pack
        replaced = False
        for i, r in enumerate(registered):
            if _norm(r.get("id")).upper() == rid or _norm(r.get("slug")) == e["slug"]:
                registered[i] = {**r, **entry}
                replaced = True
                break
            if e.get("reg") and _norm(r.get("id")).upper() == _norm(e["reg"]).upper():
                registered[i] = {**r, **entry}
                replaced = True
                break
        if not replaced and rid not in existing_ids:
            registered.append(entry)

    # Move matching ready entries into do_not_resubmit inside correction_sync
    sync = reg.setdefault("correction_sync_dec12", {})
    ready = sync.get("ready_to_register") or []
    do_not = sync.get("do_not_resubmit") or []
    targets = all_target_ids()
    still_ready = []
    for item in ready:
        aid = _norm(item.get("article_id"))
        if _id_match(aid, targets):
            item["outcome"] = OUTCOME
            item["note"] = NOTE_FA
            for e in USER_REGISTERED:
                if _id_match(aid, set(e["article_ids"]) | {e["slug"]}):
                    item["journal"] = e["journal"]
                    if e.get("reg"):
                        item["reg"] = e["reg"]
                    break
            do_not.append(item)
        else:
            still_ready.append(item)
    sync["ready_to_register"] = still_ready
    sync["do_not_resubmit"] = do_not
    sync["user_registered_10_dec12"] = {
        "note": NOTE_FA,
        "slugs": [e["slug"] for e in USER_REGISTERED],
        "gmail_regs": {e["slug"]: e.get("reg") for e in USER_REGISTERED},
        "updated": NOW_TEHRAN,
    }

    # Clear from user_registering_now when present
    urn = reg.get("user_registering_now") or []
    if isinstance(urn, list):
        reg["user_registering_now"] = [
            x
            for x in urn
            if not any(s in str(x).lower() for s in [e["slug"] for e in USER_REGISTERED] + ["gridguard", "ilift"])
        ]

    note = (
        f"\n\n[{NOW_TEHRAN}] User registered 10 packs ({NOTE_FA}). "
        f"Gmail IDs attached where found: "
        + ", ".join(f"{e['slug']}={e.get('reg') or '—'}" for e in USER_REGISTERED)
        + ". Do not resubmit."
    )
    reg["report_fa"] = (reg.get("report_fa") or "") + note
    _save(path, reg)


def apply_revive() -> None:
    path = DATA / "articles_revive_queue.json"
    rv = _load(path)
    rv["updated"] = NOW_ISO
    targets = all_target_ids()
    active = rv.setdefault("active_ok_do_not_resubmit", [])
    active_ids = {_norm(a.get("id")).lower() for a in active}

    for e in USER_REGISTERED:
        if e["slug"] in active_ids:
            for a in active:
                if _norm(a.get("id")).lower() == e["slug"]:
                    a["reg"] = e.get("reg") or a.get("reg")
                    a["journal"] = e["journal"]
                    a["status"] = "submitted"
                    a["since"] = "2026-12-12"
                    a["note"] = NOTE_FA
            continue
        active.append(
            {
                "id": e["slug"],
                "reg": e.get("reg"),
                "journal": e["journal"],
                "status": "submitted",
                "since": "2026-12-12",
                "note": NOTE_FA + (f" · {e['reg_note']}" if e.get("reg_note") else ""),
                "pack": e["pack"],
            }
        )

    for item in rv.get("revive_queue") or []:
        aid = _norm(item.get("id") or item.get("article_id") or item.get("product"))
        if not _id_match(aid, targets):
            continue
        item["correction_outcome"] = OUTCOME
        item["status"] = STATUS_REG
        item["user_must"] = "Do not resubmit — " + NOTE_FA
        for e in USER_REGISTERED:
            if _id_match(aid, set(e["article_ids"]) | {e["slug"]}):
                item["target_journal"] = e["journal"]
                if e.get("reg"):
                    item["reg"] = e["reg"]
                break

    rv["user_registered_10_dec12"] = {
        "note": NOTE_FA,
        "slugs": [e["slug"] for e in USER_REGISTERED],
        "gmail_regs": {e["slug"]: e.get("reg") for e in USER_REGISTERED},
    }
    _save(path, rv)


def patch_articles_md() -> None:
    path = ROOT / "ARTICLES.md"
    text = path.read_text(encoding="utf-8")
    gmail_line = ", ".join(
        f"{e['slug']}" + (f" `{e['reg']}`" if e.get("reg") else " (no Gmail MS#)")
        for e in USER_REGISTERED
    )
    block = (
        f"Latest mirror ({NOW_TEHRAN}, **user-registered 10 packs**): "
        f"Parsa registered ward-census, tumour, persian-discharge, barekat-genomics, "
        f"gridguard, claimsguard, smart-triage, hai-sentinel, ilift, mrna. "
        f"Status → `{STATUS_REG}`; note `{NOTE_FA}`. "
        f"Gmail IDs where confirmed: {gmail_line}. "
        f"Actual hosts sometimes differ from pack targets (persian→CMPB, claims→JBI, "
        f"smart-triage→IJMI, hai→IJID). "
        f"**Correction executor / owner = `{CORRECTION_EXECUTOR}`**. "
        f"Excel: `exports/articles/latest.xlsx` (overwrite only). Next-20 list in "
        f"coordinator store `docs/next-20-packs-dec12.md`."
    )
    # Replace the "Latest mirror" paragraph if present
    if "Latest mirror" in text:
        text = re.sub(
            r"Latest mirror \(.*?(?=\n\nStill With Editor|\n\n### |\Z)",
            block + "\n\n",
            text,
            count=1,
            flags=re.S,
        )
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    # Extend still-with-editor line with new IDs
    add_ids = [
        e["reg"] for e in USER_REGISTERED if e.get("reg")
    ]
    extra = (
        " Newly user-registered (do not resubmit): "
        + ", ".join(add_ids)
        + "; plus ward-census / barekat-genomics / gridguard / hai-sentinel (MS# pending or absent in Gmail)."
    )
    if "Still With Editor" in text and "Newly user-registered" not in text:
        text = text.replace(
            "Mutate board:",
            extra + " Mutate board:",
            1,
        )
    path.write_text(text, encoding="utf-8")


def patch_state_md() -> None:
    path = ROOT / "docs" / "state.md"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    note = (
        f"\n\n## Articles registry — {NOW_TEHRAN}\n\n"
        f"User registered 10 packs (`{NOTE_FA}`). Marked `{STATUS_REG}` in JSON/Excel. "
        f"Gmail MS# attached where found. Dashboard art_registry + Excel regenerated.\n"
    )
    if "User registered 10 packs" not in text:
        path.write_text(text.rstrip() + note, encoding="utf-8")


def patch_art_registry() -> None:
    path = DATA / "articles_export" / "article_registry.json"
    if not path.exists():
        return
    payload = _load(path)
    payload["updated"] = NOW_TEHRAN
    # Annotate matching list items when product/title matches
    needles = {
        "ward": "ward-census",
        "tumour": "tumour",
        "persian": "persian-discharge",
        "barekat": "barekat-genomics",
        "gridguard": "gridguard",
        "claims": "claimsguard",
        "triage": "smart-triage",
        "hai": "hai-sentinel",
        "ilift": "ilift",
        "mrna": "mrna",
        "controlled release": "mrna",
        "petrobras 3w": "ilift",
    }
    by_slug = {e["slug"]: e for e in USER_REGISTERED}
    for item in payload.get("list") or []:
        blob = json.dumps(item, ensure_ascii=False).lower()
        for needle, slug in needles.items():
            if needle in blob and slug in by_slug:
                e = by_slug[slug]
                item["status"] = "sent"
                item["registration_status"] = STATUS_REG
                item["note"] = NOTE_FA
                item["journal"] = e["journal"]
                if e.get("reg"):
                    item["reg"] = e["reg"]
                    item["manuscript_id"] = e["reg"]
                break
    # Append a compact summary board for dashboard consumers
    payload["user_registered_10_dec12"] = {
        "note": NOTE_FA,
        "count": 10,
        "items": [
            {
                "slug": e["slug"],
                "journal": e["journal"],
                "reg": e.get("reg"),
                "status": STATUS_REG,
            }
            for e in USER_REGISTERED
        ],
    }
    # Count helpers for dashboard
    payload["status_board"] = {
        "registered_do_not_resubmit_added": 10,
        "note": NOTE_FA,
        "updated": NOW_TEHRAN,
    }
    _save(path, payload)


def main() -> None:
    tasks = apply_correction_tasks()
    apply_worklist()
    apply_registration()
    apply_revive()
    patch_articles_md()
    patch_state_md()
    patch_art_registry()
    print(
        json.dumps(
            {
                "updated": NOW_TEHRAN,
                "note": NOTE_FA,
                "tasks_open": tasks.get("open"),
                "tasks_closed": tasks.get("closed"),
                "slugs": [e["slug"] for e in USER_REGISTERED],
                "gmail_regs": {e["slug"]: e.get("reg") for e in USER_REGISTERED},
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
