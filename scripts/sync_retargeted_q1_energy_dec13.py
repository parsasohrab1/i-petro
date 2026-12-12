#!/usr/bin/env python3
"""Mark retargeted Q1 SUB-0 energy/water packs in i-petro registry (13 Dec 2026)."""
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
OUTCOME = "pack_ready — Q1 fee-free retarget"
CORRECTION_EXECUTOR = "AI agent (Cursor)"
STATUS_AWAITING = "در انتظار ثبت"

ITEMS = [
    {
        "slug": "adwr-jhe",
        "article_ids": ["adwr-jhe", "ADWR-D-26-02170"],
        "title": "Where Do Conformal Streamflow Forecast Intervals Fail? Gauge-Level and Flow-State Coverage on 120 USGS Gauges",
        "journal": "Journal of Hydrology",
        "journal_url": "https://www.editorialmanager.com/hydrol/",
        "pack": "retargeted-q1/adwr-jhe/برای-ثبت",
        "trl": "TRL4",
        "repo_url": "https://github.com/parsasohrab1/articles-hydrogate-streamflow",
        "gaps": "MUTEX vs adwr-streamflow; no dual HydroGate HYDROL90703; optional precip/LSTM.",
        "pre": "Use retargeted-q1 pack only; SUPERSEDED older JHE packs. Choose subscription / no OA.",
        "force_status": True,
    },
    {
        "slug": "adwr-streamflow",
        "article_ids": ["adwr-streamflow", "adwr-streamflow-jhe"],
        "title": "Where Do Conformal Streamflow Forecast Intervals Fail? Gauge-Level and Flow-State Coverage on 120 USGS Gauges",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "journal_url": "https://ascelibrary.org/journal/jwrmd5",
        "pack": "retargeted-q1/adwr-streamflow/برای-ثبت",
        "trl": "TRL4",
        "repo_url": "https://github.com/parsasohrab1/articles-hydrogate-streamflow",
        "gaps": "MUTEX vs adwr-jhe (same study). ASCE page charges unverified.",
        "pre": "Register only ONE of adwr-jhe/adwr-streamflow; decline OA APC.",
        "force_status": True,
    },
    {
        "slug": "eign-methanol",
        "article_ids": ["eign_2027_gas", "eign-methanol"],
        "title": "Predictive Monitoring of Reformer Tube Creep and Methanol Catalyst Degradation: Generic Methods for Natural Gas to Methanol Plants",
        "journal": "Chemical Engineering Journal",
        "journal_url": "https://www.editorialmanager.com/cej/",
        "pack": "retargeted-q1/eign-methanol/برای-ثبت",
        "trl": "TRL3",
        "repo_url": "https://github.com/parsasohrab1/-Khalij-Apadana-Reformer-Methanol-Loop-Digital-Twin-System-",
        "gaps": "Plant UT/catalyst history needed before TRL4/5.",
        "pre": "VERIFY EIGN-2027 before full paper; subscription / no Gold OA.",
        "force_status": True,
    },
    {
        "slug": "spe-routing",
        "article_ids": ["p_spe", "spe-routing"],
        "title": "Adaptive Multi-Criteria Data Routing for Heterogeneous Oil & Gas Field Telecom: A Design Study",
        "journal": "Geoenergy Science and Engineering",
        "journal_url": "https://www.editorialmanager.com/geoen/",
        "pack": "retargeted-q1/spe-routing/برای-ثبت",
        "trl": "TRL3",
        "repo_url": "https://github.com/parsasohrab1/articles-adaptive-data-routing-og-telecom",
        "gaps": "Runnable simulator + link traces for TRL4.",
        "pre": "VERIFY SPE OE 2027; no unverified 99.97% uptime claims; no Gold OA.",
        "force_status": True,
    },
    {
        "slug": "global-eor",
        "article_ids": ["global_energy_show_2027", "global-eor", "global-eor-jpept", "GEOEN47559"],
        "title": "AI-Based Optimization of Gas, Chemical, and Steam Injection for Enhanced Oil Recovery: Reservoir Simulation Design Study",
        "journal": "Fuel",
        "journal_url": "https://www.editorialmanager.com/jfue/",
        "pack": "retargeted-q1/global-eor/برای-ثبت",
        "trl": "TRL3-4",
        "repo_url": "https://github.com/parsasohrab1/iEOR",
        "gaps": "No closed-loop / history-matched field case.",
        "pre": "No dual EGYR EORScreen; do not return to GEOEN/JPEPT; subscription / no OA.",
        "force_status": True,
    },
    {
        "slug": "stratguard-reliability",
        "article_ids": ["stratguard-reliability"],
        "title": "How Reliable Are Conformal Facies Sets? Well-by-Well Coverage and Certified Reservoir-Fraction Bounds on SEG 2016 and FORCE 2020 Well Logs",
        "journal": "Geoenergy Science and Engineering",
        "journal_url": "https://www.editorialmanager.com/geoen/",
        "pack": "retargeted-q1/stratguard-reliability/برای-ثبت",
        "trl": "TRL4-5",
        "repo_url": "https://github.com/parsasohrab1/articles-stratguard-facies",
        "gaps": "Check overlap vs CAGEO-D-26-02428; per-facies coverage; field pilot absent.",
        "pre": "Use retargeted-q1 pack; subscription / no Gold OA.",
        "force_status": True,
    },
    {
        "slug": "ccus",
        "article_ids": ["p_ccus", "ccus"],
        "title": "An Intelligent Energy and Carbon Management Platform for Petrochemical Plants",
        "journal": "Journal of Cleaner Production",
        "journal_url": "https://www.editorialmanager.com/jclepro/",
        "pack": "retargeted-q1/ccus/برای-ثبت",
        "trl": "TRL3-4",
        "repo_url": "",
        "gaps": "MUTEX with applied-energy-petro (same iEMS family).",
        "pre": "Register only ONE of ccus / applied-energy-petro at JCP; no Gold OA; no field capture claims.",
        "force_status": True,
    },
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def match_ids(row_id: str, ids: list[str]) -> bool:
    rid = (row_id or "").strip().lower()
    return rid in {i.strip().lower() for i in ids}


def upsert_row(rows: list[dict], item: dict) -> str:
    updated = 0
    for r in rows:
        # Never overwrite a clearly registered HydroGate JoH row that only shares ADWR reject id incorrectly
        if r.get("id") == "ADWR-D-26-02170" and "HYDROL90703" in str(r.get("journal", "")):
            # Leave the confused registered pointer alone; update via adwr-streamflow / adwr-jhe rows instead
            if item["slug"] == "adwr-jhe":
                continue
        if match_ids(r.get("id", ""), item["article_ids"]) or match_ids(
            r.get("evidence_id", ""), item["article_ids"]
        ):
            r["journal"] = item["journal"]
            r["journal_url"] = item["journal_url"]
            r["title"] = item["title"] or r.get("title")
            if item.get("repo_url"):
                r["repo_url"] = item["repo_url"]
            r["trl"] = item["trl"]
            r["correction_outcome"] = OUTCOME
            r["next_action"] = (
                f"ثبت در {item['journal']} از مسیر {item['pack']} — اشتراک/بدون OA؛ ایجنت Submit نمی‌کند"
            )
            r["remaining_gaps"] = f"{item['pre']} | {item['gaps']}"
            r["correction_owner"] = CORRECTION_EXECUTOR
            r["action_owner_stage"] = f"{CORRECTION_EXECUTOR} / pack_ready_q1_sub0"
            r["last_status_change"] = NOW_TEHRAN
            r["pack_path"] = item["pack"]
            r["pack_slug"] = item["slug"]
            if item.get("force_status"):
                # Do not flip truly registered articles; only awaiting / change-journal style rows
                st = r.get("article_status") or ""
                if "ثبت شده و در انتظار داوری" not in st:
                    r["article_status"] = STATUS_AWAITING
            r["handled"] = "انجام‌شده"
            updated += 1
    if updated:
        return f"updated:{updated}"
    rows.append(
        {
            "id": item["slug"],
            "reg": item["slug"],
            "title": item["title"],
            "journal": item["journal"],
            "repo_url": item.get("repo_url") or "",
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
            "next_action": (
                f"ثبت در {item['journal']} از مسیر {item['pack']} — اشتراک/بدون OA؛ ایجنت Submit نمی‌کند"
            ),
            "action_owner_stage": f"{CORRECTION_EXECUTOR} / pack_ready_q1_sub0",
            "last_status_change": NOW_TEHRAN,
            "evidence_id": item["slug"],
            "handled": "انجام‌شده",
            "correction_owner": CORRECTION_EXECUTOR,
            "correction_task_id": f"art_retarget_q1_{item['slug']}",
            "correction_task_status": "باز",
            "pack_path": item["pack"],
            "pack_slug": item["slug"],
            "sources": ["retargeted_q1_energy_dec13"],
            "pending": [],
        }
    )
    return "appended"


def main():
    rows_doc = load(DATA / "articles_registry_rows.json")
    rows = rows_doc["rows"]
    actions = {}
    for item in ITEMS:
        actions[item["slug"]] = upsert_row(rows, item)

    from agent import articles_registry_xlsx as reg

    xlsx_path = reg.write_xlsx(rows, reg.EXPORT_DIR / "latest.xlsx")
    json_path = reg.write_rows_json(rows)

    articles = ROOT / "ARTICLES.md"
    text = articles.read_text(encoding="utf-8")
    marker = "### Retargeted Q1 fee-free energy packs (13 Dec 2026)"
    block = (
        f"\n{marker}\n"
        f"- Updated `{NOW_TEHRAN}` by AI agent: seven packs retargeted to Scimago-Q1 SUB-0 journals "
        f"(adwr-jhe→JoH, adwr-streamflow→ASCE JWRPM, eign-methanol→CEJ, spe-routing→Geoenergy, "
        f"global-eor→Fuel, stratguard-reliability→Geoenergy, ccus→JCP).\n"
        f"- Canonical packs: articles-manuscripts `retargeted-q1/<slug>/برای-ثبت` "
        f"(branch `cursor/retarget-q1-energy-3eb2`). Older `*-upload` / journal-change folders marked SUPERSEDED.\n"
        f"- MUTEX: adwr-jhe XOR adwr-streamflow; ccus XOR applied-energy-petro; no dual HydroGate HYDROL90703; "
        f"no dual EGYR EORScreen.\n"
        f"- Actions: `{json.dumps(actions, ensure_ascii=False)}`.\n"
    )
    if marker in text:
        import re

        text = re.sub(
            r"\n### Retargeted Q1 fee-free energy packs \(13 Dec 2026\).*?(?=\n### |\n## |\Z)",
            block,
            text,
            flags=re.S,
        )
    else:
        text = text.rstrip() + "\n" + block
    articles.write_text(text, encoding="utf-8")

    reg_status = load(DATA / "articles_registration_status.json")
    reg_status["retargeted_q1_energy_dec13"] = {
        "updated": NOW_ISO,
        "executor": CORRECTION_EXECUTOR,
        "outcome": OUTCOME,
        "slugs": [x["slug"] for x in ITEMS],
        "journals": {x["slug"]: x["journal"] for x in ITEMS},
        "actions": actions,
    }
    dump(DATA / "articles_registration_status.json", reg_status)

    # overwrite store docs registry (single file)
    store_xlsx = Path(
        "/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/docs/articles-registry.xlsx"
    )
    store_xlsx.write_bytes(Path(xlsx_path).read_bytes())
    art_xlsx = Path(
        "/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/artifacts/articles-registry.xlsx"
    )
    try:
        art_xlsx.write_bytes(Path(xlsx_path).read_bytes())
    except Exception as exc:
        print("artifacts xlsx skip:", exc)

    print(
        json.dumps(
            {
                "xlsx": str(xlsx_path),
                "json": str(json_path),
                "store_xlsx": str(store_xlsx),
                "actions": actions,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
