#!/usr/bin/env python3
"""Mark remaining-packs shard A articles as pack_ready with chosen journals.

Universe: coordinator remaining-universe-dec12.md shard A.
No portal Submit/Withdraw. Correction executor = AI agent.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEHRAN = ZoneInfo("Asia/Tehran")
NOW_TEHRAN = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M Asia/Tehran")
NOW_ISO = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")
OUTCOME = "pack_ready"
CORRECTION_EXECUTOR = "AI agent (Cursor)"
STATUS_AWAITING = "در انتظار ثبت"

SHARD_A = [
    {
        "slug": "adwr-jhe",
        "article_ids": ["ADWR-D-26-02170", "adwr-streamflow", "adwr-jhe"],
        "title": "Where Do Conformal Streamflow Forecast Intervals Fail? Gauge-Level and Flow-State Coverage on 120 USGS Gauges",
        "journal": "Journal of Hydrologic Engineering (ASCE)",
        "journal_url": "https://ascelibrary.org/journal/jhyeff",
        "pack": "adwr-jhe-upload/برای-ثبت",
        "trl": "TRL4",
        "repo_url": "https://github.com/parsasohrab1/articles-hydrogate-streamflow",
        "gaps": "Optional precip/snow forcing and LSTM baseline.",
        "pre": "Do not dual-submit with HydroGate HYDROL90703; do not resubmit ADWR.",
    },
    {
        "slug": "avguard",
        "article_ids": ["avguard", "c_aei-ai-trust-aviation"],
        "title": "What Share of Field Values Stated by a Language Model Match the NTSB Record? A Sample of Public Occurrence Narratives",
        "journal": "Safety Science",
        "journal_url": "https://www.editorialmanager.com/safsci/",
        "pack": "avguard-upload/برای-ثبت",
        "trl": "TRL4",
        "repo_url": "https://github.com/parsasohrab1/articles-avguard-grounding",
        "gaps": "Confirm repo visibility; optional larger LLM comparison.",
        "pre": "No active journal MS# found in Gmail for this framing.",
    },
    {
        "slug": "eign-methanol",
        "article_ids": ["eign_2027_gas", "eign-methanol"],
        "title": "Predictive Monitoring of Reformer Tube Creep and Methanol Catalyst Degradation: Generic Methods for Natural Gas to Methanol Plants",
        "journal": "Chemical Engineering Research and Design",
        "journal_url": "https://www.editorialmanager.com/cherd/",
        "pack": "eign-methanol-upload/برای-ثبت",
        "trl": "TRL3",
        "repo_url": "https://github.com/parsasohrab1/-Khalij-Apadana-Reformer-Methanol-Loop-Digital-Twin-System-",
        "gaps": "Needs plant UT/catalyst history before TRL4/5.",
        "pre": "VERIFY EIGN-2027 conference status before journal full-paper submit.",
    },
    {
        "slug": "inescape",
        "article_ids": ["p_aimed", "inescape"],
        "title": "INEsCape: Open-Source AI Platform for Esophageal Cancer Risk Prediction with Pre-Registered Prognostic Validation",
        "journal": "Artificial Intelligence in Medicine",
        "journal_url": "https://www.editorialmanager.com/aiim/",
        "pack": "inescape-upload/برای-ثبت",
        "trl": "TRL5-retrospective-prognostic-module",
        "repo_url": "https://github.com/parsasohrab1/Intelligent-software-for-diagnosing-and-treating-esophageal-cancer",
        "gaps": "Not clearly better than AJCC stage alone; no prospective validation.",
        "pre": "AIMed 2027 abstract under_review — confirm dual-publication policy.",
    },
    {
        "slug": "lnp-stereo",
        "article_ids": ["s_aimh", "lnp-stereo"],
        "title": "Stereochemistry-Aware Representations for Predicting Lipid-Nanoparticle Transfection: A Preliminary Study on Cis/Trans Lipids",
        "journal": "Journal of Chemical Information and Modeling",
        "journal_url": "https://pubs.acs.org/journal/jcisd8",
        "pack": "lnp-stereo-upload/برای-ثبت",
        "trl": "TRL3-4-preliminary",
        "repo_url": "https://github.com/parsasohrab1/barekat-gen-therapy",
        "gaps": "Multi-seed CIs; matched isomer pairs; GNN baselines.",
        "pre": "AiMH 2027 abstract VERIFY; attorney review of stereo featurisation.",
    },
    {
        "slug": "spe-routing",
        "article_ids": ["p_spe", "spe-routing"],
        "title": "Adaptive Multi-Criteria Data Routing for Heterogeneous Oil & Gas Field Telecom: A Design Study",
        "journal": "Journal of Petroleum Exploration and Production Technology",
        "journal_url": "https://link.springer.com/journal/13202",
        "pack": "spe-routing-upload/برای-ثبت",
        "trl": "TRL3",
        "repo_url": "https://github.com/parsasohrab1/articles-adaptive-data-routing-og-telecom",
        "gaps": "Runnable simulator + link traces with CIs for TRL4.",
        "pre": "VERIFY SPE OE 2027 abstract; do not claim unverified 99.97% uptime.",
    },
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def match_ids(row_id: str, ids: list[str]) -> bool:
    """Exact id match only (avoid avguard ⊆ uavguard)."""
    rid = (row_id or "").strip().lower()
    return rid in {i.strip().lower() for i in ids}


def upsert_row(rows: list[dict], item: dict) -> str:
    """Update matching rows or append a new awaiting-reg row. Returns action."""
    updated = 0
    for r in rows:
        if match_ids(r.get("id", ""), item["article_ids"]) or match_ids(
            r.get("evidence_id", ""), item["article_ids"]
        ):
            r["journal"] = item["journal"]
            r["journal_url"] = item["journal_url"]
            r["title"] = item["title"] or r.get("title")
            r["repo_url"] = item["repo_url"]
            r["trl"] = item["trl"]
            r["correction_outcome"] = OUTCOME
            r["next_action"] = OUTCOME
            r["remaining_gaps"] = f"{item['pre']} | {item['gaps']}"
            r["correction_owner"] = CORRECTION_EXECUTOR
            r["action_owner_stage"] = f"{CORRECTION_EXECUTOR} / pack_ready"
            r["last_status_change"] = NOW_TEHRAN
            r["pack_path"] = item["pack"]
            r["pack_slug"] = item["slug"]
            r["article_status"] = STATUS_AWAITING
            r["handled"] = "انجام‌شده"
            updated += 1
    if updated:
        return f"updated:{updated}"
    # append
    rows.append(
        {
            "id": item["slug"],
            "reg": item["slug"],
            "title": item["title"],
            "journal": item["journal"],
            "repo_url": item["repo_url"],
            "trl": item["trl"],
            "trl_confidence": "agent_assessed",
            "trl_evidence": item["trl"],
            "data_status": "",
            "data_evidence": "",
            "article_status": STATUS_AWAITING,
            "journal_url": item["journal_url"],
            "performer": "Mohammad Parsa Sohrabi",
            "original_performer": "Mohammad Parsa Sohrabi",
            "correction_outcome": OUTCOME,
            "portal_action_exact": "",
            "remaining_gaps": f"{item['pre']} | {item['gaps']}",
            "next_action": OUTCOME,
            "action_owner_stage": f"{CORRECTION_EXECUTOR} / pack_ready",
            "last_status_change": NOW_TEHRAN,
            "evidence_id": item["slug"],
            "handled": "انجام‌شده",
            "correction_owner": CORRECTION_EXECUTOR,
            "correction_task_id": f"art_pack_{item['slug']}",
            "correction_task_status": "باز",
            "pack_path": item["pack"],
            "pack_slug": item["slug"],
            "sources": ["remaining_packs_shard_a"],
            "pending": [],
        }
    )
    return "appended"


def main():
    rows_doc = load(DATA / "articles_registry_rows.json")
    rows = rows_doc["rows"]
    actions = {}
    for item in SHARD_A:
        actions[item["slug"]] = upsert_row(rows, item)

    # rewrite excel via registry module
    from agent import articles_registry_xlsx as reg

    # Keep structure expected by write_rows_json / write_xlsx
    xlsx_path = reg.write_xlsx(rows, reg.EXPORT_DIR / "latest.xlsx")
    json_path = reg.write_rows_json(rows)

    # ARTICLES.md note
    articles = ROOT / "ARTICLES.md"
    text = articles.read_text(encoding="utf-8")
    marker = "### Remaining packs shard A (12 Dec 2026)"
    block = (
        f"\n{marker}\n"
        f"- Updated `{NOW_TEHRAN}` by AI agent: six packs marked `{OUTCOME}` "
        f"(adwr-jhe, avguard, eign-methanol, inescape, lnp-stereo, spe-routing).\n"
        f"- Packs live in articles-manuscripts `*-upload/برای-ثبت` "
        f"(branch `cursor/remaining-packs-shard-a-046a`).\n"
        f"- Actions: `{json.dumps(actions, ensure_ascii=False)}`.\n"
    )
    if marker in text:
        # replace from marker to next ### or end of short insert zone
        import re

        text = re.sub(
            r"\n### Remaining packs shard A \(12 Dec 2026\).*?(?=\n### |\n## |\Z)",
            block,
            text,
            flags=re.S,
        )
    else:
        text = text.rstrip() + "\n" + block
    articles.write_text(text, encoding="utf-8")

    # registration status note
    reg_status = load(DATA / "articles_registration_status.json")
    reg_status["remaining_packs_shard_a"] = {
        "updated": NOW_ISO,
        "executor": CORRECTION_EXECUTOR,
        "outcome": OUTCOME,
        "slugs": [x["slug"] for x in SHARD_A],
        "journals": {x["slug"]: x["journal"] for x in SHARD_A},
        "actions": actions,
    }
    dump(DATA / "articles_registration_status.json", reg_status)

    print(json.dumps({"xlsx": str(xlsx_path), "json": str(json_path), "actions": actions}, indent=2))


if __name__ == "__main__":
    main()
