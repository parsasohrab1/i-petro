#!/usr/bin/env python3
"""Mark remaining-packs shard C articles as pack_ready with chosen journals.

No portal Submit. Overwrites exports/articles/latest.xlsx in place.
"""
from __future__ import annotations

import json
import sys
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

SHARD_C = [
    {
        "slug": "applied-energy-petro",
        "match": ["applied_energy_elsevier", "Design of Real-Time Energy Forecasting"],
        "journal": "Journal of Cleaner Production",
        "portal": "https://www.editorialmanager.com/jclepro/",
        "pack": "applied-energy-petro-upload/برای-ثبت",
        "title": "Design of Real-Time Energy Forecasting and Carbon Accounting System for Petrochemical Units Using Virtual Sample Generation",
        "trl": "TRL 3–4 design/methods",
        "note": "pack_ready · mutex with ccus (same iEMS product)",
    },
    {
        "slug": "ccus",
        "match": ["p_ccus", "Intelligent Energy and Carbon Management Platform"],
        "journal": "Carbon Capture Science & Technology",
        "portal": "https://www.editorialmanager.com/ccst/",
        "pack": "ccus-upload/برای-ثبت",
        "title": "An Intelligent Energy and Carbon Management Platform for Petrochemical Plants",
        "trl": "TRL 3–4 design (mutex with applied-energy-petro)",
        "note": "pack_ready_mutex_with_applied-energy-petro",
    },
    {
        "slug": "healthinfo",
        "match": ["p_healthinfo", "Integrated Health Informatics Platform"],
        "journal": "BMC Medical Informatics and Decision Making",
        "portal": "https://bmcmedinformdecismak.biomedcentral.com/",
        "pack": "healthinfo-upload/برای-ثبت",
        "title": "An Integrated Health Informatics Platform for Heterogeneous Clinical Data Integration and Analytics",
        "trl": "TRL 4 software/methods",
        "note": "pack_ready · HEALTHINFO abstract VERIFY dual-pub rules",
    },
    {
        "slug": "ioch",
        "match": ["p_ioch", "Intelligent Diagnostic Kit", "qPCR"],
        "journal": "SLAS Technology",
        "portal": "https://mc.manuscriptcentral.com/slas",
        "pack": "ioch-upload/برای-ثبت",
        "title": "Intelligent Analysis of Diagnostic-Kit qPCR Curves: Software Validation in a Simulated Relevant Environment",
        "trl": "Software TRL 4–5 simulated only; clinical TRL 4",
        "note": "pack_ready · simulated TRL5 re-run PASS 2026-12-12",
    },
    {
        "slug": "nuclear-openset",
        "match": ["s_front_nuc", "Open-Set Identification of Nuclear Plant Accidents"],
        "journal": "Nuclear Engineering and Design",
        "portal": "https://www.editorialmanager.com/nued/",
        "pack": "nuclear-openset-upload/برای-ثبت",
        "title": "Open-Set Identification of Nuclear Plant Accidents: How Reliably Are Unknown Accident Types Detected in Simulator Data?",
        "trl": "TRL 4 simulator/NPPAD component",
        "note": "pack_ready · distinct from blocked npp-hmi",
    },
    {
        "slug": "xai-clinical",
        "match": ["ADVEI-D-26-13928", "Layered Explainable Artificial Intelligence Framework", "97687"],
        "journal": "Engineering Applications of Artificial Intelligence",
        "portal": "https://www.editorialmanager.com/eaai/",
        "pack": "xai-clinical-upload/برای-ثبت",
        "title": "A Layered Explainable Artificial Intelligence Framework for Trustworthy Clinical Decision Support with Foundation Models",
        "trl": "Prior AEI case-study evidence; no new clinical re-run",
        "note": "pack_ready · complete EAAI transfer Incomplete before dual path",
    },
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def row_matches(row: dict, needles: list[str]) -> bool:
    blob = " ".join(
        str(row.get(k) or "")
        for k in ("id", "reg", "title", "journal", "sources", "correction_outcome", "next_action")
    ).lower()
    return any(n.lower() in blob for n in needles)


def main() -> int:
    rows_path = DATA / "articles_registry_rows.json"
    rows_doc = load(rows_path)
    rows = rows_doc.get("rows") or []
    matched = {c["slug"]: 0 for c in SHARD_C}

    for row in rows:
        for cfg in SHARD_C:
            if row_matches(row, cfg["match"]):
                matched[cfg["slug"]] += 1
                row["journal"] = cfg["journal"]
                row["journal_url"] = cfg["portal"]
                row["trl"] = cfg["trl"]
                row["correction_outcome"] = OUTCOME
                row["next_action"] = (
                    f"pack_ready · register at {cfg['journal']} · pack `{cfg['pack']}` · {cfg['note']}"
                )
                row["action_owner_stage"] = "user register when ready (agent no portal Submit)"
                row["last_status_change"] = NOW_TEHRAN
                row["article_status"] = "در انتظار ثبت"
                row["handled"] = "انجام‌شده"
                row["correction_owner"] = CORRECTION_EXECUTOR
                # keep pending false-ish
                row["pending"] = False

    rows_doc["updated"] = NOW_ISO
    rows_doc["count"] = len(rows)
    # refresh status_counts
    from collections import Counter

    rows_doc["status_counts"] = dict(Counter(r.get("article_status") for r in rows))
    dump(rows_path, rows_doc)

    # registration_status annotation
    reg_path = DATA / "articles_registration_status.json"
    reg = load(reg_path)
    reg["remaining_packs_shard_c_dec12"] = {
        "updated": NOW_TEHRAN,
        "executor": CORRECTION_EXECUTOR,
        "packs": [
            {
                "slug": c["slug"],
                "journal": c["journal"],
                "portal": c["portal"],
                "pack": c["pack"],
                "status": OUTCOME,
                "note": c["note"],
            }
            for c in SHARD_C
        ],
        "matched_rows": matched,
    }
    reg["updated"] = NOW_ISO
    dump(reg_path, reg)

    # ARTICLES.md short note
    art = ROOT / "ARTICLES.md"
    text = art.read_text(encoding="utf-8")
    marker = "### Remaining packs shard C (12 Dec 2026 Asia/Tehran)"
    block = (
        f"{marker}\n"
        f"- Executor: `{CORRECTION_EXECUTOR}`.\n"
        f"- Six packs marked `{OUTCOME}` with chosen journals "
        "(JCP / CCST mutex / BMC MIDM / SLAS Technology / NED / EAAI).\n"
        f"- Manuscripts PR branch: `cursor/remaining-packs-shard-c-84e6`.\n"
        f"- Updated: {NOW_TEHRAN}.\n"
    )
    if marker in text:
        # replace existing block until next ### or end
        import re

        text = re.sub(
            rf"{re.escape(marker)}.*?(?=\n### |\Z)",
            block + "\n",
            text,
            count=1,
            flags=re.S,
        )
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    art.write_text(text, encoding="utf-8")

    # regenerate excel
    sys.path.insert(0, str(ROOT))
    from agent import articles_registry_xlsx as xlsx

    result = xlsx.build_workbook()
    print("matched", matched)
    print("xlsx", result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
