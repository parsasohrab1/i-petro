#!/usr/bin/env python3
"""Reconcile registry with Gmail-backed registered-articles list (2026-12-12).

- Flip registry rows whose Gmail status is rejected but Excel still says awaiting review.
- Append new Gmail-confirmed submissions into registration_status.
- Refresh exports/articles/latest.xlsx (+ rows JSON) and copy registry to store docs.
Does not mutate portals.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
STORE_DOCS = Path("/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/docs")
TEHRAN = ZoneInfo("Asia/Tehran")
NOW_TEHRAN = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M Asia/Tehran")
NOW_ISO = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")

# Gmail rejected but registry still "ثبت شده و در انتظار داوری"
GMAIL_REJECTED_MS = [
    "JPSE-D-26-00829",
    "APEN-D-26-31176",
    "ADVEI-D-26-14033",
    "ADVEI-D-26-14095",
    "ENB-D-26-10504",
    "APEN-D-26-30105",
    "ai-4753624",
    "GEOEN47559",
    "machines-4711156",
    "ENGEOS-D-26-00436",
    "hydrology-4687792",
]

# New Gmail confirmations on 2026-12-12 not previously in registration_status.registered
NEW_SUBMISSIONS = [
    {"id": "ADVEI-D-26-14751", "journal": "Advanced Engineering Informatics", "pack": "controltune-upload/برای-ثبت",
     "title": "How Often Does Uncertainty-Aware PI Tuning Change the Outcome? A Loop-by-Loop Audit on Public Process Identification Records",
     "status": "rejected_same_day_2026-12-12", "submitted_local": "2026-12-12T12:45"},
    {"id": "GEOEN47915", "journal": "Journal of Petroleum Science and Engineering", "pack": "healthinfo-upload/برای-ثبت",
     "title": "An Integrated Health Informatics Platform for Heterogeneous Clinical Data Integration and Analytics: Architecture, Interoperability Tests, and Honest Limits",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:54"},
    {"id": "GEOEN47916", "journal": "Journal of Petroleum Science and Engineering", "pack": "qrngaudit",
     "title": "Position-dependent bias limits randomness extraction in public bit sequences from nine IBM quantum computers",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T17:01"},
    {"id": "GEOEN47917", "journal": "Journal of Petroleum Science and Engineering", "pack": "stratguard",
     "title": "Log Zonation by Change-Point Segmentation for Drilling and Completion Data: A Neutral Result on Eight SEG 2016 Wells",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T17:01"},
    {"id": "GEOEN47918", "journal": "Journal of Petroleum Science and Engineering", "pack": "readmitcal",
     "title": "ReadmitCal: Are 30-Day Readmission Models for Patients with Diabetes Already Calibrated? A Negative Result on 69990 Patients",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T17:02"},
    {"id": "GEOEN47919", "journal": "Journal of Petroleum Science and Engineering", "pack": "inescape-upload/برای-ثبت",
     "title": "INEsCape: An Open-Source AI Platform for Esophageal Cancer Risk Prediction and Clinical Decision Support, with a Pre-Registered Retrospective Validation of its Prognostic Module",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T17:08"},
    {"id": "GEOEN47920", "journal": "Journal of Petroleum Science and Engineering", "pack": "intellisys-uav-upload/برای-ثبت",
     "title": "Multi-Mode Adaptive Decision System for UAV Missions: Design and Simulation Study",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T17:10"},
    {"id": "GEOEN47921", "journal": "Journal of Petroleum Science and Engineering", "pack": "isci-clinical-upload/برای-ثبت",
     "title": "Intelligent Analysis of Diagnostic-Kit qPCR Curves: Software Validation in a Simulated Relevant Environment with Honest Limits on Clinical TRL",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T17:17"},
    {"id": "GEOEN47922", "journal": "Journal of Petroleum Science and Engineering", "pack": "lnp-stereo-upload/برای-ثبت",
     "title": "Stereochemistry-Aware Representations for Predicting Lipid-Nanoparticle Transfection: A Preliminary Study on Cis/Trans Lipids",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T17:19"},
    {"id": "AIIM-D-26-08565", "journal": "Artificial Intelligence In Medicine", "pack": "explainguard-upload/برای-ثبت",
     "title": "ExplainGuard: Faithfulness Testing of Saliency Maps on Chest X-Rays, and Why Gradient Explanations Can Be Worse than Random",
     "status": "with_editor", "submitted_local": "2026-12-12T16:51"},
    {"id": "AIIM-D-26-08566", "journal": "Artificial Intelligence In Medicine", "pack": "apexasset",
     "title": "A Conservative Lower Bound on Remaining Useful Life as an Add-On to an Asset Life-Cycle Digital Twin: Evidence from NASA IMS Bearing Data",
     "status": "with_editor", "submitted_local": "2026-12-12T16:53"},
    {"id": "POTE-D-26-01482", "journal": "Polymer Testing", "pack": "srmg",
     "title": "Soft Sensing of Melt Index in Multi-Grade Polyethylene Production: Benchmarking against the Last-Laboratory-Value Baseline",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:47"},
    {"id": "BAE-D-26-11188", "journal": "Building and Environment", "pack": "cisesi-caldrift",
     "title": "How Well Can the Next Qubit Calibration Be Forecast? Conformal Bounds on T1 Drift in Public IBM Quantum Calibration History",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:42"},
    {"id": "BAE-D-26-11187", "journal": "Building and Environment", "pack": "hvac-upload/برای-ثبت",
     "title": "How much HVAC electricity in small public buildings falls outside opening hours? A seven-month measurement study",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:12"},
    {"id": "JOIM-D-26-01530", "journal": "Journal of Integrative Medicine", "pack": "barekat-genomics-upload/برای-ثبت",
     "title": "pgx-jimh", "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:19"},
    {"id": "JOIM-D-26-01531", "journal": "Journal of Integrative Medicine", "pack": "media-imagingqc-upload/برای-ثبت",
     "title": "media-imagingqc", "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:29"},
    {"id": "JOCSCI-D-26-03942", "journal": "Journal of Computational Science", "pack": "qshot",
     "title": "Shot-Budget Allocation for Pauli-Sum Observables: A Simulation Study of Weighted Allocation and Classical Shadows",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:19"},
    {"id": "JFUE-D-26-16563", "journal": "Fuel", "pack": "gasturbine-fuel-upload/برای-ثبت",
     "title": "gasturbine-fuel", "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:07"},
    {"id": "COMPTC-D-26-03411", "journal": "Computational and Theoretical Chemistry", "pack": "stretchwatch",
     "title": "StretchWatch: Loss of the Hartree–Fock Reference along Bond-Stretching Curves, with Relevance to Quantum Energy Materials",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:05"},
    {"id": "EPSR-D-26-12785", "journal": "Electric Power Systems Research", "pack": "qgridpart",
     "title": "QAOA for Splitting a Power Network into Two Islands: A Comparison with Greedy and Spectral Partitioning on the IEEE 14-Bus Case",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T16:05"},
    {"id": "EPSR-D-26-12783", "journal": "Electric Power Systems Research", "pack": "gridguard-upload/برای-ثبت",
     "title": "Class-Conditional Reliability of Conformal Abstention for Power-Grid Stability Screening under Covariate Shift",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T15:26"},
    {"id": "IMU-D-26-01039", "journal": "Informatics in Medicine Unlocked", "pack": "leakgraph-upload/برای-ثبت",
     "title": "Leak Alarms on the BattLeDIM L-Town Simulated Benchmark: A Conformal Threshold Does Not Hold Its False-Alarm Target",
     "status": "with_editor", "submitted_local": "2026-12-12T15:54"},
    {"id": "IMU-D-26-01040", "journal": "Informatics in Medicine Unlocked", "pack": "damops-upload/برای-ثبت",
     "title": "Would an Inflow Forecast Have Changed Reservoir Releases? Retrospective ResOpsUS Simulation with Conformal Intervals",
     "status": "with_editor", "submitted_local": "2026-12-12T16:03"},
    {"id": "BSPC-D-26-25856", "journal": "Biomedical Signal Processing and Control", "pack": "wearshift",
     "title": "Random Splits Overstate Wearable Activity Recognition: Per-Subject Accuracy on UCI HAR",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T15:48"},
    {"id": "CMPB-D-26-10841", "journal": "Computer Methods and Programs in Biomedicine", "pack": "omicsguard",
     "title": "OmicsGuard: A Multi-Omics Integration Framework for Cancer Biomarker Discovery and Patient Stratification",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T15:32"},
    {"id": "CMPB-D-26-10842", "journal": "Computer Methods and Programs in Biomedicine", "pack": "leakgraph-upload/برای-ثبت",
     "title": "Leak Alarms on the BattLeDIM L-Town Simulated Benchmark: A Conformal Threshold Does Not Hold Its False-Alarm Target",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T15:43"},
    {"id": "JMGM-D-26-03651", "journal": "Journal of Molecular Graphics and Modelling", "pack": "hqca-jmgm-upload/برای-ثبت",
     "title": "HQCA: A Hybrid Quantum-Classical Simulator for Drug-Target Binding Affinity Prediction with Angle-Embedded Variational Quantum Circuits",
     "status": "with_editor", "submitted_local": "2026-12-12T13:29"},
    {"id": "e784eac6-90ae-484a-97af-f62d34057dcb", "journal": "BMC Health Services Research", "pack": "ward-census-upload/برای-ثبت",
     "title": "A Data-Driven Seven-Day Ward Census Forecast and Discharge Candidate Recommender for Hospital Bed Capacity Management",
     "status": "registered_do_not_resubmit", "submitted_local": "2026-12-12T15:18",
     "note": "Springer Submission ID; RSID rs-12084564"},
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")


def main() -> None:
    email_path = DATA / "articles_email_status.json"
    reg_path = DATA / "articles_registration_status.json"
    rows_path = DATA / "articles_registry_rows.json"

    email = load(email_path)
    reg = load(reg_path)

    # 1) Email evidence for Gmail rejects
    evidence = email.setdefault("evidence", [])
    existing_regs = {e.get("reg") for e in evidence}
    for ms in GMAIL_REJECTED_MS:
        if ms in existing_regs:
            for e in evidence:
                if e.get("reg") == ms:
                    e["bucket"] = "todo"
                    e["stage"] = "rejected"
                    e["date"] = "2026-12-12"
                    e["note"] = (e.get("note") or "") + " | Gmail decision = rejected; registry sync dec12"
                    e["subject"] = e.get("subject") or f"Gmail rejected: {ms}"
            continue
        evidence.append({
            "reg": ms,
            "subject": f"Gmail decision = rejected ({ms})",
            "bucket": "todo",
            "stage": "rejected",
            "date": "2026-12-12",
            "note": "Synced from registered-articles-list Gmail reconcile",
            "from": "gmail-reconcile-dec12",
        })
    email["updated"] = NOW_TEHRAN
    save(email_path, email)

    # 2) registration_status: mark rejects + append new
    registered = reg.setdefault("registered", [])
    by_id = {r.get("id"): r for r in registered if r.get("id")}
    for ms in GMAIL_REJECTED_MS:
        if ms in by_id:
            by_id[ms]["status"] = "rejected_gmail_2026-12-12"
            by_id[ms]["gmail_reconcile"] = NOW_TEHRAN
        else:
            registered.append({
                "id": ms,
                "status": "rejected_gmail_2026-12-12",
                "gmail_reconcile": NOW_TEHRAN,
            })
            by_id[ms] = registered[-1]
    for item in NEW_SUBMISSIONS:
        mid = item["id"]
        if mid in by_id:
            by_id[mid].update({k: v for k, v in item.items() if k != "id"})
            by_id[mid]["gmail_reconcile"] = NOW_TEHRAN
        else:
            registered.append({**item, "gmail_reconcile": NOW_TEHRAN})
            by_id[mid] = registered[-1]
    reg["updated"] = NOW_ISO
    reg["report_fa"] = (reg.get("report_fa") or "") + (
        f"\n\n[{NOW_TEHRAN}] Gmail registered-articles-list reconcile: "
        f"flipped {len(GMAIL_REJECTED_MS)} rejected MS#; appended/updated {len(NEW_SUBMISSIONS)} new confirmations."
    )
    save(reg_path, reg)

    # 3) Direct row patches (export_registry classify can miss MDPI/title-only cases)
    from agent import articles_registry_xlsx as registry_xlsx

    info = registry_xlsx.export_registry(audit_lock=False, sync_tasks=True)
    rows_doc = load(rows_path)
    rows = rows_doc.get("rows") or []
    STATUS_TECH = registry_xlsx.STATUS_TECH_REJECT
    STATUS_REG = registry_xlsx.STATUS_REGISTERED_REVIEW
    flipped = []
    for row in rows:
        keys = {
            str(row.get("evidence_id") or ""),
            str(row.get("reg") or ""),
            str(row.get("id") or ""),
        }
        keys |= {k.upper() for k in keys}
        for ms in GMAIL_REJECTED_MS:
            if ms in keys or ms.upper() in keys:
                if row.get("article_status") == STATUS_REG:
                    row["article_status"] = STATUS_TECH
                    row["last_status_change"] = NOW_TEHRAN
                    row["next_action"] = "gmail rejected — technical upgrade / change journal"
                    row["correction_outcome"] = "needs host-journal change or technical upgrade"
                    flipped.append(ms)
                break
    # Mark packs that newly registered as awaiting review
    new_ids = {x["id"] for x in NEW_SUBMISSIONS if x.get("status") != "rejected_same_day_2026-12-12"}
    # Rebuild excel from patched rows
    from collections import Counter

    registry_xlsx.write_xlsx(rows, ROOT / "exports/articles/latest.xlsx")
    rows_doc["rows"] = rows
    rows_doc["updated"] = NOW_TEHRAN
    rows_doc["count"] = len(rows)
    rows_doc["status_counts"] = dict(Counter(r.get("article_status") for r in rows))
    save(rows_path, rows_doc)

    # Copy registry to store
    STORE_DOCS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "exports/articles/latest.xlsx", STORE_DOCS / "articles-registry.xlsx")
    # Ensure registered list is present in repo export
    src_list = STORE_DOCS / "registered-articles-list-dec12.xlsx"
    if src_list.exists():
        shutil.copy2(src_list, ROOT / "exports/articles/registered-articles-list.xlsx")

    out = {
        "export": info,
        "flipped_to_tech_reject": sorted(set(flipped)),
        "new_submissions": len(NEW_SUBMISSIONS),
        "gmail_rejected_ms": GMAIL_REJECTED_MS,
        "status_counts": rows_doc["status_counts"],
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
