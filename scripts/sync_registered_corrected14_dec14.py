#!/usr/bin/env python3
"""Mark the 14 corrected/journal-changed packs as user-registered (14 Dec 2026).

User (Parsa Sohrabi) registered these packs personally in journal portals on
2026-12-14. Agents must not click portals.

- Precise row-ID updates only (no broad title matching).
- Status → ثبت شده و در انتظار داوری (registry vocabulary for submitted/under review).
- Stale journals for aquiferguard / omicsguard / healthinfo / ioch / controltune / hqca
  flipped to the current Q1 host.
- Overwrites exports/articles/latest.xlsx in place (no dated copies).
- Optionally mirrors Excel to the Project store docs/articles-registry.xlsx.
"""
from __future__ import annotations

import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
STORE_DOCS = Path("/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/docs")
TEHRAN = ZoneInfo("Asia/Tehran")
NOW_TEHRAN = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M Asia/Tehran")
NOW_ISO = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")
DATE = "2026-12-14"
EXEC = "AI agent (Cursor)"
NOTE = f"ثبت توسط کاربر {DATE}"
STATUS = "ثبت شده و در انتظار داوری"
OUTCOME = "already registered / do not resubmit"

# Primary + sibling row IDs for the 14 packs (current Q1 journals).
UPDATES: dict[str, dict] = {
    # 01 adwr-jhe
    "adwr-jhe": {
        "title": "Where Do Conformal Streamflow Forecast Intervals Fail? Gauge-Level and Flow-State Coverage on 120 USGS Gauges",
        "journal": "Journal of Hydrology",
        "portal": "https://www.editorialmanager.com/hydrol/",
        "pack": "retargeted-q1/adwr-jhe/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-hydrogate-streamflow",
    },
    # 02 adwr-streamflow
    "adwr-streamflow": {
        "title": "Where Do Conformal Streamflow Forecast Intervals Fail? Gauge-Level and Flow-State Coverage on 120 USGS Gauges",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "portal": "https://www.editorialmanager.com/JRNWRENG/",
        "pack": "retargeted-q1/adwr-streamflow/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-hydrogate-streamflow",
    },
    # 03 healthinfo (stale GEOEN/JPSE → IJMI)
    "p_healthinfo": {
        "title": "An Integrated Health Informatics Platform for Heterogeneous Clinical Data Integration and Analytics: Architecture, Interoperability Tests, and Honest Limits",
        "journal": "International Journal of Medical Informatics",
        "portal": "https://www.editorialmanager.com/ijmi/",
        "pack": "retargeted-q1/healthinfo/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "GEOEN47915": {
        "title": "An Integrated Health Informatics Platform for Heterogeneous Clinical Data Integration and Analytics: Architecture, Interoperability Tests, and Honest Limits",
        "journal": "International Journal of Medical Informatics",
        "portal": "https://www.editorialmanager.com/ijmi/",
        "pack": "retargeted-q1/healthinfo/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
        "stale_fix": True,
    },
    # 04 ioch (stale GEOEN/JPSE → CMPB)
    "p_ioch": {
        "title": "Intelligent Analysis of Diagnostic-Kit qPCR Curves: Software Validation in a Simulated Relevant Environment with Honest Limits on Clinical TRL",
        "journal": "Computer Methods and Programs in Biomedicine",
        "portal": "https://www.editorialmanager.com/cmpb/",
        "pack": "retargeted-q1/ioch/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "GEOEN47921": {
        "title": "Intelligent Analysis of Diagnostic-Kit qPCR Curves: Software Validation in a Simulated Relevant Environment with Honest Limits on Clinical TRL",
        "journal": "Computer Methods and Programs in Biomedicine",
        "portal": "https://www.editorialmanager.com/cmpb/",
        "pack": "retargeted-q1/ioch/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
        "stale_fix": True,
    },
    # 05 aquiferguard (EMS, not JSTARS)
    "AquiferGuard": {
        "title": "Multi-Source InSAR and In Situ Fusion for Site-Held-Out Groundwater Head Forecasting: A Reproducible California Baseline for Water Resources Monitoring",
        "journal": "Environmental Modelling & Software",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "pack": "retargeted-q1/aquiferguard-jstars/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "ASOC-D-26-22354": {
        "title": "Multi-Source InSAR and In Situ Fusion for Site-Held-Out Groundwater Head Forecasting: A Reproducible California Baseline for Water Resources Monitoring",
        "journal": "Environmental Modelling & Software",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "pack": "retargeted-q1/aquiferguard-jstars/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
        "stale_fix": True,
    },
    # 06 telecare
    "telecare-aiim": {
        "title": "TeleCare-AI: A Rule- and Trend-Based Remote Monitoring Framework for Chronic Disease Self-Management in Resource-Constrained Primary Care Networks",
        "journal": "Journal of Medical Systems",
        "portal": "https://www.editorialmanager.com/jmeds/",
        "pack": "retargeted-q1/telecare-bmcmi/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "AIIM-D-26-07903": {
        "title": "TeleCare-AI: A Rule- and Trend-Based Remote Monitoring Framework for Chronic Disease Self-Management in Resource-Constrained Primary Care Networks",
        "journal": "Journal of Medical Systems",
        "portal": "https://www.editorialmanager.com/jmeds/",
        "pack": "retargeted-q1/telecare-bmcmi/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "JMS-TeleCare": {
        "title": "TeleCare-AI: A Rule- and Trend-Based Remote Monitoring Framework for Chronic Disease Self-Management in Resource-Constrained Primary Care Networks",
        "journal": "Journal of Medical Systems",
        "portal": "https://www.editorialmanager.com/jmeds/",
        "pack": "retargeted-q1/telecare-bmcmi/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    # 07 omicsguard (CBM, not BiB/CMPB plan)
    "omicsguard": {
        "title": "OmicsGuard: A Multi-Omics Integration Framework for Cancer Biomarker Discovery and Patient Stratification",
        "journal": "Computers in Biology and Medicine",
        "portal": "https://www.editorialmanager.com/cbm/",
        "pack": "retargeted-q1/omicsguard-bib/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "pr-2026-011017": {
        "title": "OmicsGuard: A Multi-Omics Integration Framework for Cancer Biomarker Discovery and Patient Stratification",
        "journal": "Computers in Biology and Medicine",
        "portal": "https://www.editorialmanager.com/cbm/",
        "pack": "retargeted-q1/omicsguard-bib/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
        "stale_fix": True,
    },
    # 08 hqca (JCIM, not JMGM)
    "hqca-jmgm": {
        "title": "Distribution-Free Uncertainty Intervals for Binding-Affinity Predictions: Global versus Mondrian Conformal Calibration on EGFR",
        "journal": "Journal of Chemical Information and Modeling",
        "portal": "https://pubs.acs.org/journal/jcisd8",
        "pack": "retargeted-q1/hqca-jmgm/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/HQCA-Hybrid-Quantum-Classical-Drug-Discovery",
    },
    "hqca-cibm": {
        "title": "Distribution-Free Uncertainty Intervals for Binding-Affinity Predictions: Global versus Mondrian Conformal Calibration on EGFR",
        "journal": "Journal of Chemical Information and Modeling",
        "portal": "https://pubs.acs.org/journal/jcisd8",
        "pack": "retargeted-q1/hqca-jmgm/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/HQCA-Hybrid-Quantum-Classical-Drug-Discovery",
        "stale_fix": True,
    },
    "JMGM-HQCA": {
        "title": "Distribution-Free Uncertainty Intervals for Binding-Affinity Predictions: Global versus Mondrian Conformal Calibration on EGFR",
        "journal": "Journal of Chemical Information and Modeling",
        "portal": "https://pubs.acs.org/journal/jcisd8",
        "pack": "retargeted-q1/hqca-jmgm/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/HQCA-Hybrid-Quantum-Classical-Drug-Discovery",
        "stale_fix": True,
    },
    # 09 leakgraph → ASCE JWRPM
    "ENVSOFT-D-26-04512": {
        "title": "Leak Alarms on the BattLeDIM L-Town Simulated Benchmark: A Conformal Threshold Does Not Hold Its False-Alarm Target",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "portal": "https://ascelibrary.org/journal/jwrmd5",
        "pack": "retargeted-q1/leakgraph-hydro/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "wreng-8084": {
        "title": "Leak Alarms on the BattLeDIM L-Town Simulated Benchmark: A Conformal Threshold Does Not Hold Its False-Alarm Target",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "portal": "https://ascelibrary.org/journal/jwrmd5",
        "pack": "retargeted-q1/leakgraph-hydro/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    # 10 global-eor → Fuel
    "GEOEN47559": {
        "title": "AI-Based Optimization of Gas, Chemical, and Steam Injection for Enhanced Oil Recovery: Reservoir Simulation Design Study",
        "journal": "Fuel",
        "portal": "https://www.editorialmanager.com/jfue/",
        "pack": "retargeted-q1/global-eor/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/iEOR",
    },
    "global_energy_show_2027": {
        "title": "AI-Based Optimization of Gas, Chemical, and Steam Injection for Enhanced Oil Recovery: Reservoir Simulation Design Study",
        "journal": "Fuel",
        "portal": "https://www.editorialmanager.com/jfue/",
        "pack": "retargeted-q1/global-eor/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/iEOR",
    },
    # 11 controltune → JPC
    "controltune": {
        "title": "How Often Does Uncertainty-Aware PI Tuning Change the Outcome? A Loop-by-Loop Audit on Public Process Identification Records",
        "journal": "Journal of Process Control",
        "portal": "https://www.editorialmanager.com/jprocont/",
        "pack": "journal-change/controltune-jpc/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    # 12 damops → ASCE JWRPM
    "damops": {
        "title": "Would an Inflow Forecast Have Changed Reservoir Release Plans? Retrospective ResOpsUS Simulation with Conformal Intervals",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "portal": "https://www.editorialmanager.com/JRNWRENG/",
        "pack": "journal-change/damops-jwrpm/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "ADVEI-D-26-13719": {
        "title": "Would an Inflow Forecast Have Changed Reservoir Release Plans? Retrospective ResOpsUS Simulation with Conformal Intervals",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "portal": "https://www.editorialmanager.com/JRNWRENG/",
        "pack": "journal-change/damops-jwrpm/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    # 13 ipind → IJP subscription
    "ipind": {
        "title": "Applicability Domain of Lipid-Nanoparticle Property Models: Conformal Coverage under Chemical-Series Shift",
        "journal": "International Journal of Pharmaceutics (Subscription)",
        "portal": "https://www.editorialmanager.com/ijpharm/",
        "pack": "journal-change/ipind-ijp/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/N---Barekat---IPIND---Intelligent-Platform-for-Integrated-Nanocarrier-Design",
    },
    "ADVEI-D-26-14005": {
        "title": "Applicability Domain of Lipid-Nanoparticle Property Models: Conformal Coverage under Chemical-Series Shift",
        "journal": "International Journal of Pharmaceutics (Subscription)",
        "portal": "https://www.editorialmanager.com/ijpharm/",
        "pack": "journal-change/ipind-ijp/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/N---Barekat---IPIND---Intelligent-Platform-for-Integrated-Nanocarrier-Design",
    },
    "JMADE-Incomplete-IPIND": {
        "title": "Applicability Domain of Lipid-Nanoparticle Property Models: Conformal Coverage under Chemical-Series Shift",
        "journal": "International Journal of Pharmaceutics (Subscription)",
        "portal": "https://www.editorialmanager.com/ijpharm/",
        "pack": "journal-change/ipind-ijp/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/N---Barekat---IPIND---Intelligent-Platform-for-Integrated-Nanocarrier-Design",
    },
    # 14 npp-hmi → Annals
    "npp-anucene-prior": {
        "title": "When may a PWR simulator display name an accident type? Open-set conformal naming on a public PWR simulator",
        "journal": "Annals of Nuclear Energy",
        "portal": "https://www.editorialmanager.com/anucene/",
        "pack": "journal-change/npp-hmi-annals/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
    "NED-NPP-titlepage": {
        "title": "When may a PWR simulator display name an accident type? Open-set conformal naming on a public PWR simulator",
        "journal": "Annals of Nuclear Energy",
        "portal": "https://www.editorialmanager.com/anucene/",
        "pack": "journal-change/npp-hmi-annals/برای-ثبت",
        "repo": "https://github.com/parsasohrab1/articles-manuscripts",
    },
}

PRIMARY_PACK_IDS = [
    "adwr-jhe",
    "adwr-streamflow",
    "p_healthinfo",
    "p_ioch",
    "AquiferGuard",
    "telecare-aiim",
    "omicsguard",
    "hqca-jmgm",
    "ENVSOFT-D-26-04512",
    "GEOEN47559",
    "controltune",
    "damops",
    "ipind",
    "npp-anucene-prior",
]


def write_xlsx(rows: list[dict], path: Path) -> Counter:
    headers = [
        "نام مقاله",
        "نام ژورنال",
        "ریپوی محصول مقاله (GitHub URL)",
        "بلوغ فناوری (TRL)",
        "وضعیت داده",
        "وضعیت مقاله",
        "لینک ژورنال",
        "نام انجام‌دهنده مقاله",
        "نتیجه اصلاح",
        "اقدام لازم",
        "مسئول / مرحله اقدام",
        "تاریخ آخرین تغییر وضعیت",
        "آخرین شواهد پورتال/ایمیل (شناسه)",
        "وضعیت رسیدگی",
        "مسئول اصلاح",
        "شناسه تسک",
        "وضعیت تسک",
    ]
    wb = Workbook()
    summary = wb.active
    summary.title = "خلاصه"
    counts = Counter(r.get("article_status") or "" for r in rows)
    summary["A1"] = "شمارش وضعیت مقاله"
    summary["A2"] = "وضعیت"
    summary["B2"] = "تعداد"
    rr = 3
    for status, n in counts.most_common():
        summary[f"A{rr}"] = status
        summary[f"B{rr}"] = n
        rr += 1
    summary[f"A{rr + 1}"] = "به‌روزرسانی"
    summary[f"B{rr + 1}"] = NOW_TEHRAN
    summary[f"A{rr + 2}"] = "منبع"
    summary[f"B{rr + 2}"] = (
        "i-petro registry; 14 corrected packs user-registered 2026-12-14"
    )

    ws = wb.create_sheet("رجیستری مقالات")
    for c, h in enumerate(headers, 1):
        cell = ws.cell(1, c, h)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for i, r in enumerate(rows, 2):
        vals = [
            r.get("title"),
            r.get("journal"),
            r.get("product_repo") or r.get("repo_url"),
            r.get("trl"),
            r.get("data_status"),
            r.get("article_status"),
            r.get("journal_url"),
            r.get("author") or "Mohammad Parsa Sohrabi",
            r.get("correction_outcome"),
            r.get("next_action"),
            r.get("action_owner_stage"),
            r.get("last_status_change"),
            r.get("evidence_id") or r.get("id"),
            r.get("handled"),
            r.get("correction_owner"),
            r.get("correction_task_id"),
            r.get("task_status"),
        ]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(i, c, v)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return counts


def patch_registration_status(reg: dict) -> int:
    registered = reg.setdefault("registered", [])
    existing_ids = {str(x.get("id") or x.get("pack") or "") for x in registered}
    added = 0
    for pid in PRIMARY_PACK_IDS:
        cfg = UPDATES[pid]
        key = f"user-reg-dec14-{pid}"
        if key in existing_ids or pid in existing_ids:
            # update matching entry if present
            for item in registered:
                if str(item.get("id")) in {pid, key} or str(item.get("pack", "")).endswith(
                    cfg["pack"].split("/")[0] if False else ""
                ):
                    pass
            continue
        registered.append(
            {
                "id": None,
                "key": key,
                "pack": cfg["pack"],
                "product_row_id": pid,
                "journal": cfg["journal"],
                "portal": cfg["portal"],
                "title": cfg["title"],
                "status": "registered_do_not_resubmit",
                "submitted_local": f"{DATE}T12:00",
                "note": NOTE,
                "ms": "در انتظار شماره از سامانه",
            }
        )
        added += 1
    reg["updated"] = NOW_ISO
    reg["user_registered_corrected14_dec14"] = {
        "date": DATE,
        "count": 14,
        "primary_ids": PRIMARY_PACK_IDS,
        "note": NOTE,
    }
    return added


def main() -> int:
    rows_path = DATA / "articles_registry_rows.json"
    reg_path = DATA / "articles_registration_status.json"
    xlsx_path = ROOT / "exports" / "articles" / "latest.xlsx"

    doc = json.loads(rows_path.read_text(encoding="utf-8"))
    rows = doc.get("rows") or []
    matched = 0
    stale_fixed = 0
    for r in rows:
        cfg = UPDATES.get(r.get("id"))
        if not cfg:
            continue
        matched += 1
        if cfg.get("stale_fix"):
            stale_fixed += 1
        if cfg.get("title"):
            r["title"] = cfg["title"]
        r["journal"] = cfg["journal"]
        r["journal_url"] = cfg["portal"]
        if cfg.get("repo"):
            r["product_repo"] = cfg["repo"]
            r["repo_url"] = cfg["repo"]
        r["article_status"] = STATUS
        r["correction_outcome"] = OUTCOME
        r["next_action"] = f"{OUTCOME} · {NOTE} · pack `{cfg['pack']}`"
        r["action_owner_stage"] = f"{EXEC} / registered_do_not_resubmit"
        r["last_status_change"] = f"{DATE} Asia/Tehran"
        r["handled"] = "انجام‌شده"
        r["correction_owner"] = EXEC
        r["pending"] = False

    # Daily tracker branch may drop the adwr-jhe id; ensure the JoH pack row exists.
    if not any(r.get("id") == "adwr-jhe" for r in rows):
        cfg = UPDATES["adwr-jhe"]
        rows.append(
            {
                "id": "adwr-jhe",
                "reg": "",
                "title": cfg["title"],
                "journal": cfg["journal"],
                "repo_url": cfg["repo"],
                "product_repo": cfg["repo"],
                "trl": "TRL4 open USGS gauges; conformal coverage diagnostics",
                "data_status": "واقعی",
                "article_status": STATUS,
                "journal_url": cfg["portal"],
                "author": "Mohammad Parsa Sohrabi",
                "correction_outcome": OUTCOME,
                "next_action": f"{OUTCOME} · {NOTE} · pack `{cfg['pack']}`",
                "action_owner_stage": f"{EXEC} / registered_do_not_resubmit",
                "last_status_change": f"{DATE} Asia/Tehran",
                "evidence_id": "adwr-jhe",
                "handled": "انجام‌شده",
                "correction_owner": EXEC,
                "pending": False,
                "note": "MUTEX with adwr-streamflow; user registered both 2026-12-14",
            }
        )
        matched += 1

    counts = Counter(r.get("article_status") or "" for r in rows)
    doc["rows"] = rows
    doc["updated"] = NOW_TEHRAN
    doc["count"] = len(rows)
    doc["status_counts"] = dict(counts)
    doc["user_registered_corrected14_dec14"] = {
        "date": DATE,
        "matched_row_ids": matched,
        "stale_journal_fixes": stale_fixed,
        "primary_ids": PRIMARY_PACK_IDS,
        "note": (
            "Registry status string is canonical "
            "'ثبت شده و در انتظار داوری' (= submitted / under review). "
            "User registered both adwr-jhe and adwr-streamflow despite prior MUTEX."
        ),
    }
    rows_path.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    added = patch_registration_status(reg)
    reg_path.write_text(
        json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    write_xlsx(rows, xlsx_path)

    # Mirror to store (single file overwrite)
    if STORE_DOCS.exists():
        for dest in (
            STORE_DOCS / "articles-registry.xlsx",
            STORE_DOCS / "articles" / "articles-registry.xlsx",
        ):
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(xlsx_path, dest)

    print(
        json.dumps(
            {
                "matched_rows": matched,
                "stale_journal_fixes": stale_fixed,
                "registration_entries_added": added,
                "status_counts": dict(counts),
                "xlsx": str(xlsx_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
