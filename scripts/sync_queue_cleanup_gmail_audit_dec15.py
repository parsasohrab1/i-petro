#!/usr/bin/env python3
"""Queue cleanup (JOB1) + Gmail status audit (JOB2) — 15 Dec 2026 Asia/Tehran.

JOB1: Mark prepared READY-TO-SUBMIT packs (NEW-22, RAR-15 remnants, Q1-retargeted,
journal-changed, 7 Persian papers) as `in registration (user, 2026-12-15)` and empty
the Library ready-to-submit queue. Do not delete pack content. MS# stays
`در انتظار شماره از سامانه` unless Gmail provides one.

JOB2: Apply live Gmail evidence (oil.ms.sohrabi@gmail.com) so confirmed
receipt / under-editor / reject / revise override the in-registration baseline.

Overwrites exports/articles/latest.xlsx and store docs/articles-registry.xlsx in place.
Never clicks Submit/Withdraw/Delete; never sends email.
"""
from __future__ import annotations

import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
STORE = Path("/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08")
STORE_DOCS = STORE / "docs"
TEHRAN = ZoneInfo("Asia/Tehran")
NOW_TEHRAN = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M Asia/Tehran")
NOW_ISO = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")
DATE = "2026-12-15"
AUTHOR = "محمد پارسا سهرابی"
AUTHOR_EN = "Mohammad Parsa Sohrabi"
EXEC = "AI agent (Cursor)"
MS_PENDING = "در انتظار شماره از سامانه"

STATUS_REVIEW = "ثبت شده و در انتظار داوری"
STATUS_AWAITING = "در انتظار ثبت"
STATUS_IN_REG = "in registration (user, 2026-12-15)"
STATUS_CHANGE = "ثبت شده و باید ژورنال میزبان عوض شود"
STATUS_TECH = "رد فنی / نوآوری / اعتبارسنجی ناکافی"
STATUS_RETURNED = "بازگشت برای اصلاحات نویسنده (نه رد علمی)"
STATUS_DESK = "رد اداری؛ امکان ارسال پس از رفع الزامات"
STATUS_EDITORIAL = "رد سردبیری / عدم تناسب یا اولویت ژورنال"
STATUS_TRANSFER = "پیشنهاد انتقال؛ تصمیم نویسنده لازم است"

# ─── JOB1 pack definitions (titles from Library INDEX / META) ───
NEW22 = [
    {
        "id": "bearingrul",
        "title": "Conformal Lower-Bound Remaining Useful Life Alerts for Rolling Bearings: Leave-One-Run-Out and External Validation on XJTU-SY and FEMTO",
        "journal": "Mechanical Systems and Signal Processing",
        "portal": "https://www.editorialmanager.com/mssp/",
        "pack": "1-NEW-22/01-bearingrul",
    },
    {
        "id": "twindrift",
        "title": "Digital-Twin Drift Monitoring with Conformal Residual Bands on NASA PCoE Battery Ageing Cycles: Leave-One-Cell-Out and Cross-Batch External Validation",
        "journal": "Reliability Engineering & System Safety",
        "portal": "https://www.editorialmanager.com/jress/",
        "pack": "1-NEW-22/02-twindrift",
    },
    {
        "id": "pumpprognosis",
        "title": "Event-Centered Pump Fault Prognosis on Real Sensor Streams with External Validation on UCI Hydraulic Pump Leakage Labels",
        "journal": "Reliability Engineering & System Safety",
        "portal": "https://www.editorialmanager.com/jress/",
        "pack": "1-NEW-22/03-pumpprognosis",
    },
    {
        "id": "pumpsave",
        "title": "Efficiency Lower-Bound Decision Support for Hydraulic Pumps: UCI Test-Rig Validation with OPSD Heat-Pump and Centrifugal-Pump External Checks",
        "journal": "Applied Energy",
        "portal": "https://www.editorialmanager.com/apen/",
        "pack": "1-NEW-22/04-pumpsave",
    },
    {
        "id": "piperisk",
        "title": "Pipeline Incident Significance Screening on PHMSA Records without Outcome Leakage: Temporal, Leave-One-System-Out and Cross-System External Validation",
        "journal": "Process Safety and Environmental Protection",
        "portal": "https://www.editorialmanager.com/psep/",
        "pack": "1-NEW-22/05-piperisk",
    },
    {
        "id": "loadforecast",
        "title": "Conformal Short-Term Load Forecasting on Open Power System Data: Germany Temporal Replay with Austria and Netherlands External Zero-Shot Checks",
        "journal": "Energy",
        "portal": "https://www.editorialmanager.com/egy/",
        "pack": "1-NEW-22/06-loadforecast",
    },
    {
        "id": "floodnow",
        "title": "Urban High-Flow Early Warning with Conformal Alerts: Multi-Basin USGS NWIS Operational Replay",
        "journal": "Journal of Hydrology",
        "portal": "https://www.editorialmanager.com/hydrol/",
        "pack": "1-NEW-22/07-floodnow",
        "repo": "https://github.com/parsasohrab1/articles-FloodNow",
    },
    {
        "id": "sensorqc",
        "title": "Multivariate Water-Quality Sensor QC and Drift Alarms on USGS NWIS Continuous Records: Software Prototype and Operational Replay",
        "journal": "Environmental Modelling & Software",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "pack": "1-NEW-22/08-sensorqc",
        "repo": "https://github.com/parsasohrab1/articles-SensorQC",
    },
    {
        "id": "reusetwin",
        "title": "Digital-Twin Software for Membrane Fouling Forecasts and Multi-Objective Setpoints with Cross-Dataset Validation on Public UF Field and Lab Membrane Records",
        "journal": "Environmental Modelling & Software",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "pack": "1-NEW-22/09-reusetwin",
        "repo": "https://github.com/parsasohrab1/articles-ReuseTwin",
    },
    {
        "id": "declinecal-offshore",
        "title": "Conformal Decline-Curve Calibration on Public Norwegian Offshore Production with Equinor Volve External Validation",
        "journal": "Geoenergy Science and Engineering",
        "portal": "https://www.editorialmanager.com/geoen/",
        "pack": "1-NEW-22/10-declinecal-offshore",
        "repo": "https://github.com/parsasohrab1/articles-declinecal-offshore",
    },
    {
        "id": "flightdelay",
        "title": "Operational Flight-Delay Risk Classification on Full BTS On-Time Performance: Temporal, Carrier-Held-Out, and Cross-Season Validation with Daily Replay",
        "journal": "Safety Science",
        "portal": "https://www.editorialmanager.com/safsci/",
        "pack": "1-NEW-22/11-flightdelay",
        "repo": "https://github.com/parsasohrab1/articles-FlightDelay",
    },
    {
        "id": "quantumbench",
        "title": "Reproducible Quantum Device Benchmarking from Real IBM Calibration Snapshots in Aer Noise-Model Operational Replay",
        "journal": "Computer Physics Communications",
        "portal": "https://www.editorialmanager.com/cpc/",
        "pack": "1-NEW-22/12-quantumbench",
        "repo": "https://github.com/parsasohrab1/articles-QuantumBench",
        "note": "Gmail host = CPC (COMPHY), not Quantum journal pack target",
    },
    {
        "id": "clincal",
        "title": "Post-Hoc Calibration and Conformal Reliability Alerts on Real Clinical Tables",
        "journal": "Computers in Biology and Medicine",
        "portal": "https://www.editorialmanager.com/cbm/",
        "pack": "1-NEW-22/13-clincal",
    },
    {
        "id": "npa-volumetrics",
        "title": "MRI-Derived Brain Volumetrics for Dementia Screening Alerts",
        "journal": "Computers in Biology and Medicine",
        "portal": "https://www.editorialmanager.com/cbm/",
        "pack": "1-NEW-22/14-npa-volumetrics",
    },
    {
        "id": "diagtriage",
        "title": "Diagnostic Triage Ranking with Conformal Abstention",
        "journal": "International Journal of Medical Informatics",
        "portal": "https://www.editorialmanager.com/ijmi/",
        "pack": "1-NEW-22/15-diagtriage",
    },
    {
        "id": "riskstrat",
        "title": "Conformal Risk Stratification with Abstention on UCI Diabetes 130",
        "journal": "Artificial Intelligence in Medicine",
        "portal": "https://www.editorialmanager.com/aiim/",
        "pack": "1-NEW-22/16-riskstrat",
    },
    {
        "id": "qkernelaudit",
        "title": "Auditing Quantum-Inspired Fidelity Kernels Against Classical RBF",
        "journal": "Quantum",
        "portal": "https://quantum-journal.org/",
        "pack": "1-NEW-22/17-qkernelaudit",
    },
    {
        "id": "qsysprofile",
        "title": "Multi-Site IBM Calibration Snapshot Profiling",
        "journal": "Quantum",
        "portal": "https://quantum-journal.org/",
        "pack": "1-NEW-22/18-qsysprofile",
    },
    {
        "id": "ccus",
        "title": "Design of Real-Time Energy Forecasting and Carbon Accounting System for Petrochemical Units Using Virtual Sample Generation",
        "journal": "Journal of Cleaner Production",
        "portal": "https://www.editorialmanager.com/jclepro/",
        "pack": "1-NEW-22/19-ccus",
        "aliases": ["p_ccus", "applied_energy_elsevier"],
    },
    {
        "id": "eign-methanol",
        "title": "Predictive Monitoring of Reformer Tube Creep and Methanol Catalyst Degradation: Generic Methods for Natural Gas to Methanol Plants",
        "journal": "Chemical Engineering Research and Design",
        "portal": "https://www.editorialmanager.com/cherd/",
        "pack": "1-NEW-22/20-eign-methanol",
        "aliases": ["eign_2027_gas"],
        "note": "Gmail host = CHERD (not CEJ pack target)",
    },
    {
        "id": "spe-routing",
        "title": "Adaptive Multi-Criteria Data Routing for Heterogeneous Oil & Gas Field Telecom: A Design Study",
        "journal": "Geoenergy Science and Engineering",
        "portal": "https://www.editorialmanager.com/geoen/",
        "pack": "1-NEW-22/21-spe-routing",
        "aliases": ["p_spe"],
    },
    {
        "id": "stratguard-reliability",
        "title": "How Reliable Are Conformal Facies Sets? Well-by-Well Coverage and Certified Reservoir-Fraction Bounds on SEG 2016 and FORCE 2020 Well Logs",
        "journal": "Geoenergy Science and Engineering",
        "portal": "https://www.editorialmanager.com/geoen/",
        "pack": "1-NEW-22/22-stratguard-reliability",
    },
]

PERSIAN7 = [
    {
        "id": "fa-aisgfhs01-digital-twin",
        "title": "Digital Twin Gas Turbine — AISGFHS01 (Persian conference pack)",
        "journal": "AISGFHS01 — اولین کنفرانس بین‌المللی هوش مصنوعی، حکمرانی هوشمند و آینده انسان و جامعه",
        "portal": "https://www.aigfs.ir/home",
        "pack": "docs/iran-articles/1-digital-twin-gas-turbine",
    },
    {
        "id": "fa-aidsml01-fcdd",
        "title": "FCDD — AIDSML01 (Persian conference pack)",
        "journal": "AIDSML01 — heavadig.ir",
        "portal": "https://heavadig.ir/1324-2/",
        "pack": "docs/iran-articles/2-fcdd",
    },
    {
        "id": "fa-aicnf05-ai-dss-island",
        "title": "AI-DSS Island — تخصیص بهینه منابع یادگیری ماشین (AICNF05)",
        "journal": "AICNF05",
        "portal": "",
        "pack": "docs/iran-articles/3-ai-dss-island",
    },
    {
        "id": "fa-jiaco04-ipind",
        "title": "IPIND — JIACO04 (Persian conference pack)",
        "journal": "JIACO04 — چهارمین همایش آینده‌پژوهی هوش مصنوعی",
        "portal": "https://jiac-org.ir",
        "pack": "docs/iran-articles/4-ipind",
    },
    {
        "id": "fa-dmce03-genomics",
        "title": "Barekat Genomics — DMCE03 / dm2026",
        "journal": "DMCE03 — سومین همایش ملی هوش مصنوعی و داده کاوی در علوم زیستی",
        "portal": "https://conf.khsh.iau.ir/dm2026/fa",
        "pack": "docs/medical-articles/1-genomics-khsh-dm2026",
    },
    {
        "id": "fa-aimcnfe04-neuropredict",
        "title": "NeuroPredict-AI — AIMCNFE04 (Persian medical conference pack)",
        "journal": "AIMCNFE04",
        "portal": "",
        "pack": "docs/medical-articles/2-neuro-predict-AIMCNFE04",
        "aliases": ["p_gs"],
    },
    {
        "id": "fa-medlife2027-ipind",
        "title": "IPIND — MedLife2027 (Persian medical conference pack)",
        "journal": "MedLife2027",
        "portal": "",
        "pack": "docs/medical-articles/3-ipind-medlife2027",
    },
]

# Primary IDs already marked registered on 14 Dec (corrected/journal-changed).
# Keep them out of ready queue; Gmail may override status.
CORRECTED14_IDS = [
    "adwr-jhe",
    "adwr-streamflow",
    "p_healthinfo",
    "GEOEN47915",
    "p_ioch",
    "GEOEN47921",
    "AquiferGuard",
    "ASOC-D-26-22354",
    "telecare-aiim",
    "AIIM-D-26-07903",
    "JMS-TeleCare",
    "omicsguard",
    "pr-2026-011017",
    "hqca-jmgm",
    "hqca-cibm",
    "JMGM-HQCA",
    "ENVSOFT-D-26-04512",
    "wreng-8084",
    "GEOEN47559",
    "global_energy_show_2027",
    "controltune",
    "damops",
    "ADVEI-D-26-13719",
    "ipind",
    "ADVEI-D-26-14005",
    "JMADE-Incomplete-IPIND",
    "npp-anucene-prior",
    "NED-NPP-titlepage",
]

# Gmail-confirmed updates (JOB2). Keys = registry row id (or new id).
GMAIL_UPDATES: dict[str, dict] = {
    # NEW-22 confirmations
    "bearingrul": {
        "status": STATUS_REVIEW,
        "reg": "MSSP26-9853",
        "journal": "Mechanical Systems and Signal Processing",
        "portal": "https://www.editorialmanager.com/mssp/",
        "date": "2026-12-14",
        "evidence": "Gmail: MSSP26-9853 confirming submission",
        "action": "Monitor MSSP; no resubmit",
    },
    "twindrift": {
        "status": STATUS_REVIEW,
        "reg": "JRESS-D-26-10569",
        "journal": "Reliability Engineering & System Safety",
        "portal": "https://www.editorialmanager.com/jress/",
        "date": "2026-12-14",
        "evidence": "Gmail: JRESS-D-26-10569 confirming submission",
        "action": "Monitor RESS; no resubmit",
    },
    "pumpprognosis": {
        "status": STATUS_REVIEW,
        "reg": "JRESS-D-26-10570",
        "journal": "Reliability Engineering & System Safety",
        "portal": "https://www.editorialmanager.com/jress/",
        "date": "2026-12-14",
        "evidence": "Gmail: JRESS-D-26-10570 confirming submission",
        "action": "Monitor RESS; no resubmit",
    },
    "pumpsave": {
        "status": STATUS_REVIEW,
        "reg": "APEN-D-26-32360",
        "journal": "Applied Energy",
        "portal": "https://www.editorialmanager.com/apen/",
        "date": "2026-12-14",
        "evidence": "Gmail: APEN-D-26-32360 confirming submission",
        "action": "Monitor APEN; no resubmit",
    },
    "piperisk": {
        "status": STATUS_REVIEW,
        "reg": "PSEP-D-26-11513",
        "journal": "Process Safety and Environmental Protection",
        "portal": "https://www.editorialmanager.com/psep/",
        "date": "2026-12-14",
        "evidence": "Gmail: PSEP-D-26-11513 manuscript number",
        "action": "Monitor PSEP; no resubmit",
    },
    "loadforecast": {
        "status": STATUS_REVIEW,
        "reg": "EGY-D-26-30588",
        "journal": "Energy",
        "portal": "https://www.editorialmanager.com/egy/",
        "date": "2026-12-14",
        "evidence": "Gmail: EGY-D-26-30588 confirming submission",
        "action": "Monitor Energy; do not dual-submit ENB",
    },
    "floodnow": {
        "status": STATUS_REVIEW,
        "reg": "HYDROL91221",
        "journal": "Journal of Hydrology",
        "portal": "https://www.editorialmanager.com/hydrol/",
        "date": "2026-12-14",
        "evidence": "Gmail: HYDROL91221 confirming submission",
        "action": "Monitor JoH; avoid dual with HydroGate HYDROL90703",
    },
    "sensorqc": {
        "status": STATUS_REVIEW,
        "reg": "ENVSOFT-D-26-04645",
        "journal": "Environmental Modelling & Software",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "date": "2026-12-14",
        "evidence": "Gmail: ENVSOFT-D-26-04645 confirming submission",
        "action": "Monitor EMS; keep distinct from LeakGraph/ReuseTwin",
    },
    "reusetwin": {
        "status": STATUS_REVIEW,
        "reg": "ENVSOFT-D-26-04644",
        "journal": "Environmental Modelling & Software",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "date": "2026-12-14",
        "evidence": "Gmail: ENVSOFT-D-26-04644 confirming submission",
        "action": "Monitor EMS; keep distinct from SensorQC",
    },
    "declinecal-offshore": {
        "status": STATUS_REVIEW,
        "reg": "GEOEN47951",
        "journal": "Geoenergy Science and Engineering",
        "portal": "https://www.editorialmanager.com/geoen/",
        "date": "2026-12-14",
        "evidence": "Gmail: GEOEN47951 acknowledgement of receipt",
        "action": "Monitor GEOEN; avoid dual with iLift/global-EOR",
    },
    "flightdelay": {
        "status": STATUS_REVIEW,
        "reg": "SAFETY-D-26-05473",
        "journal": "Safety Science",
        "portal": "https://www.editorialmanager.com/safsci/",
        "date": "2026-12-14",
        "evidence": "Gmail: SAFETY-D-26-05473 confirming submission",
        "action": "Monitor Safety Science; keep distinct from AvGuard",
    },
    "quantumbench": {
        "status": STATUS_REVIEW,
        "reg": "COMPHY-D-26-01713",
        "journal": "Computer Physics Communications",
        "portal": "https://www.editorialmanager.com/cpc/",
        "date": "2026-12-14",
        "evidence": "Gmail: COMPHY-D-26-01713 confirming submission (CPC, not Quantum)",
        "action": "Monitor CPC; pack target was Quantum — host mismatch noted",
    },
    "ccus": {
        "status": STATUS_REVIEW,
        "reg": "JCLEPRO-D-26-42794",
        "journal": "Journal of Cleaner Production",
        "portal": "https://www.editorialmanager.com/jclepro/",
        "date": "2026-12-15",
        "evidence": "Gmail: JCLEPRO-D-26-42794 Editor handles (15 Dec)",
        "action": "Monitor JCP; MUTEX with applied-energy-petro if still open",
    },
    "applied_energy_elsevier": {
        "status": STATUS_REVIEW,
        "reg": "JCLEPRO-D-26-42794",
        "journal": "Journal of Cleaner Production",
        "portal": "https://www.editorialmanager.com/jclepro/",
        "date": "2026-12-15",
        "evidence": "Gmail: JCLEPRO-D-26-42794 (same study family as ccus pack)",
        "action": "Same MS as ccus/JCLEPRO — do not dual-submit Applied Energy",
    },
    "p_ccus": {
        "status": STATUS_REVIEW,
        "reg": "JCLEPRO-D-26-42794",
        "journal": "Journal of Cleaner Production",
        "portal": "https://www.editorialmanager.com/jclepro/",
        "date": "2026-12-15",
        "evidence": "Gmail: JCLEPRO-D-26-42794",
        "action": "Conference abstract row; full paper at JCP — monitor only",
    },
    "eign-methanol": {
        "status": STATUS_REVIEW,
        "reg": MS_PENDING,
        "journal": "Chemical Engineering Research and Design",
        "portal": "https://www.editorialmanager.com/cherd/",
        "date": "2026-12-14",
        "evidence": "Gmail: CHERD submission confirmation (MS# pending editor assignment)",
        "action": "Monitor CHERD; pack target was CEJ — host is CHERD",
    },
    "eign_2027_gas": {
        "status": STATUS_IN_REG,
        "date": DATE,
        "evidence": "Conference abstract path; full paper at CHERD",
        "action": "Confirm EIGN-2027 abstract vs CHERD full-paper dual-publication policy",
    },
    "spe-routing": {
        "status": STATUS_REVIEW,
        "reg": "GEOEN47946",
        "journal": "Geoenergy Science and Engineering",
        "portal": "https://www.editorialmanager.com/geoen/",
        "date": "2026-12-14",
        "evidence": "Gmail: GEOEN47946 acknowledgement; also NETJOURNAL-D-26-02676 rejected 15 Dec",
        "action": "CRITICAL: dual path NET+GEOEN — withdraw NET leftover if any; keep GEOEN only",
    },
    "p_spe": {
        "status": STATUS_IN_REG,
        "date": DATE,
        "evidence": "SPE OE 2027 abstract row; full paper at GEOEN47946",
        "action": "Confirm SPE OE abstract vs GEOEN dual-publication policy",
    },
    "stratguard-reliability": {
        "status": STATUS_REVIEW,
        "reg": "GEOEN47947",
        "journal": "Geoenergy Science and Engineering",
        "portal": "https://www.editorialmanager.com/geoen/",
        "date": "2026-12-14",
        "evidence": "Gmail: GEOEN47947 acknowledgement of receipt",
        "action": "Monitor GEOEN; prior CAGEO-D-26-02428 desk-rejected (code availability)",
    },
    # Corrected-14 confirmations / overrides
    "adwr-jhe": {
        "status": STATUS_REVIEW,
        "reg": "HYDROL91215",
        "journal": "Journal of Hydrology",
        "portal": "https://www.editorialmanager.com/hydrol/",
        "date": "2026-12-14",
        "evidence": "Gmail: HYDROL91215 confirming submission",
        "action": "MUTEX with adwr-streamflow/WRENG-8097 — user registered both",
    },
    "adwr-streamflow": {
        "status": STATUS_REVIEW,
        "reg": "WRENG-8097",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "portal": "https://www.editorialmanager.com/JRNWRENG/",
        "date": "2026-12-14",
        "evidence": "Gmail: WRENG-8097 sent to Editor",
        "action": "MUTEX with adwr-jhe/HYDROL91215 — user registered both",
    },
    "p_healthinfo": {
        "status": STATUS_REVIEW,
        "reg": "IJMEDI-D-26-07763",
        "journal": "International Journal of Medical Informatics",
        "portal": "https://www.editorialmanager.com/ijmi/",
        "date": "2026-12-14",
        "evidence": "Gmail: IJMEDI-D-26-07763 confirming handling editor",
        "action": "Monitor IJMI",
    },
    "GEOEN47915": {
        "status": STATUS_REVIEW,
        "reg": "IJMEDI-D-26-07763",
        "journal": "International Journal of Medical Informatics",
        "portal": "https://www.editorialmanager.com/ijmi/",
        "date": "2026-12-14",
        "evidence": "Stale GEOEN host → IJMI (Gmail IJMEDI-D-26-07763)",
        "action": "Stale GEOEN row; active host IJMI",
    },
    "p_ioch": {
        "status": STATUS_REVIEW,
        "reg": "CMPB-D-26-10975",
        "journal": "Computer Methods and Programs in Biomedicine",
        "portal": "https://www.editorialmanager.com/cmpb/",
        "date": "2026-12-14",
        "evidence": "Gmail: CMPB-D-26-10975 confirming submission",
        "action": "Monitor CMPB",
    },
    "GEOEN47921": {
        "status": STATUS_REVIEW,
        "reg": "CMPB-D-26-10975",
        "journal": "Computer Methods and Programs in Biomedicine",
        "portal": "https://www.editorialmanager.com/cmpb/",
        "date": "2026-12-14",
        "evidence": "Stale GEOEN host → CMPB",
        "action": "Stale GEOEN row; active host CMPB",
    },
    "AquiferGuard": {
        "status": STATUS_REVIEW,
        "reg": "ENVSOFT-D-26-04641",
        "journal": "Environmental Modelling & Software",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "date": "2026-12-14",
        "evidence": "Gmail: ENVSOFT-D-26-04641 confirming handling editor",
        "action": "Monitor EMS; decline ASOC transfer if still open",
    },
    "telecare-aiim": {
        "status": STATUS_REVIEW,
        "reg": "CIBM-D-26-08576",
        "journal": "Computers in Biology and Medicine",
        "portal": "https://www.editorialmanager.com/cbm/",
        "date": "2026-12-14",
        "evidence": "Gmail: CIBM-D-26-08576 confirming submission (host=CBM, not JMS pack)",
        "action": "Monitor CBM; pack target was JMS — host mismatch",
    },
    "AIIM-D-26-07903": {
        "status": STATUS_EDITORIAL,
        "reg": "AIIM-D-26-07903",
        "date": "2026-12-14",
        "evidence": "Prior AIIM reject; new host CIBM-D-26-08576",
        "action": "Do not resubmit AIIM; active path is CBM TeleCare",
    },
    "omicsguard": {
        "status": STATUS_CHANGE,
        "reg": "CIBM-D-26-08575",
        "journal": "Computers in Biology and Medicine",
        "portal": "https://www.editorialmanager.com/cbm/",
        "date": "2026-12-14",
        "evidence": "Gmail: CIBM-D-26-08575 desk reject — simultaneous submission ethics",
        "action": "USER ACTION: resolve dual-submission; withdraw other live copy; retarget new host",
    },
    "pr-2026-011017": {
        "status": STATUS_CHANGE,
        "reg": "CIBM-D-26-08575",
        "date": "2026-12-14",
        "evidence": "Linked OmicsGuard CBM reject (simultaneous submission)",
        "action": "Same study as omicsguard — change journal after clearing dual path",
    },
    "ENVSOFT-D-26-04512": {
        "status": STATUS_REVIEW,
        "reg": "WRENG-8096",
        "journal": "Journal of Water Resources Planning and Management (ASCE)",
        "portal": "https://www.editorialmanager.com/JRNWRENG/",
        "date": "2026-12-14",
        "evidence": "Gmail: WRENG-8096 sent to Editor (LeakGraph)",
        "action": "Monitor ASCE JWRPM; WRENG-8084 Sent Back still needs user decision",
    },
    "wreng-8084": {
        "status": STATUS_RETURNED,
        "reg": "WRENG-8084",
        "date": "2026-12-14",
        "evidence": "Prior Sent Back; new LeakGraph path WRENG-8096",
        "action": "USER ACTION: complete or abandon WRENG-8084 Sent Back (ASCE login)",
    },
    "GEOEN47559": {
        "status": STATUS_TRANSFER,
        "reg": "GEOEN47559",
        "date": "2026-12-15",
        "evidence": "Gmail transfer reminder still open; Fuel PDF approval pending for redesign",
        "action": "USER ACTION: decline GEOEN transfer if Fuel path is active; approve Fuel PDF",
    },
    "controltune": {
        "status": STATUS_REVIEW,
        "reg": "JPROCONT-D-26-01403",
        "journal": "Journal of Process Control",
        "portal": "https://www.editorialmanager.com/jprocont/",
        "date": "2026-12-14",
        "evidence": "Gmail: JPROCONT-D-26-01403 confirming handling editor",
        "action": "Monitor JPC; confirm JGGC-D-26-01308 withdrawal remains closed",
    },
    "npp-anucene-prior": {
        "status": STATUS_REVIEW,
        "reg": "ANUCENE-D-26-02277",
        "journal": "Annals of Nuclear Energy",
        "portal": "https://www.editorialmanager.com/anucene/",
        "date": "2026-12-14",
        "evidence": "Gmail: ANUCENE-D-26-02277 confirming submission",
        "action": "Monitor Annals; unrelated ANUCENE-D-26-02091 is review-invite cancelled",
    },
    "NED-NPP-titlepage": {
        "status": STATUS_REVIEW,
        "reg": "ANUCENE-D-26-02277",
        "journal": "Annals of Nuclear Energy",
        "portal": "https://www.editorialmanager.com/anucene/",
        "date": "2026-12-14",
        "evidence": "Gmail: ANUCENE-D-26-02277",
        "action": "Same study as npp-anucene-prior",
    },
    # Broader Gmail decisions
    "CAGEO-D-26-02428": {
        "status": STATUS_DESK,
        "reg": "CAGEO-D-26-02428",
        "date": "2026-12-14",
        "evidence": "Gmail desk reject: missing Computer Code Availability / README",
        "action": "Do not resubmit CAGEO without code section; GEOEN47947 is active StratGuard path",
    },
    "uavguard": {
        "status": STATUS_TRANSFER,
        "reg": "MEAS-D-26-26938",
        "date": "2026-12-14",
        "evidence": "Gmail: Measurement reject + transfer recommendation",
        "action": "USER ACTION: decline or accept Measurement transfer; choose new host",
    },
    "MEAS-D-26-26938": {
        "status": STATUS_TRANSFER,
        "reg": "MEAS-D-26-26938",
        "date": "2026-12-14",
        "evidence": "Gmail reject + transfer",
        "action": "USER ACTION: decide transfer for propeller-fault paper",
    },
    "BAE-D-26-11187": {
        "status": STATUS_TRANSFER,
        "reg": "BAE-D-26-11187",
        "date": "2026-12-14",
        "evidence": "Gmail: Building and Environment transfer offer → Energy & Buildings",
        "action": "USER ACTION: Agree/Decline transfer to ENB by Apr 2027 (do not auto-click)",
    },
    "JOIM-D-26-01530": {
        "status": STATUS_EDITORIAL,
        "reg": "JOIM-D-26-01530",
        "date": "2026-12-15",
        "evidence": "Gmail: JOIM reject pgx-jimh (editorial board initial review)",
        "action": "USER ACTION: retarget pgx-jimh to new journal",
    },
    "JOIM-D-26-01531": {
        "status": STATUS_EDITORIAL,
        "reg": "JOIM-D-26-01531",
        "date": "2026-12-15",
        "evidence": "Gmail: JOIM reject media-imagingqc",
        "action": "USER ACTION: retarget media-imagingqc to new journal",
    },
    "IMU-D-26-01040": {
        "status": STATUS_DESK,
        "reg": "IMU-D-26-01040",
        "date": "2026-12-14",
        "evidence": "Gmail: IMU desk reject (insufficient competitiveness)",
        "action": "DamOps ASCE path is primary; do not return to IMU",
    },
    "NETJOURNAL-D-26-02676": {
        "status": STATUS_EDITORIAL,
        "reg": "NETJOURNAL-D-26-02676",
        "date": "2026-12-15",
        "evidence": "Gmail: NET reject spe-routing (quality bar) — wrong host for telecom paper",
        "action": "Do not resubmit NET; GEOEN47946 is the intended path",
        "title": "Adaptive Multi-Criteria Data Routing for Heterogeneous Oil & Gas Field Telecom: A Design Study",
        "journal": "Nuclear Engineering and Technology",
        "portal": "https://www.editorialmanager.com/netjournal/",
        "create_if_missing": True,
    },
    "e784eac6-90ae-484a-97af-f62d34057dcb": {
        "status": STATUS_RETURNED,
        "reg": "e784eac6-90ae-484a-97af-f62d34057dcb",
        "date": "2026-12-14",
        "evidence": "Gmail: BMC Health Services Research — amendment required",
        "action": "USER ACTION: complete BMC amendment for ward-census",
    },
    "AIIM-D-26-08565": {
        "status": STATUS_EDITORIAL,
        "reg": "AIIM-D-26-08565",
        "date": "2026-12-13",
        "evidence": "Gmail: AIIM reject ExplainGuard",
        "action": "Continue correction task / new host",
    },
}


def _base_row(cfg: dict, status: str) -> dict:
    return {
        "id": cfg["id"],
        "reg": "",
        "title": cfg["title"],
        "journal": cfg["journal"],
        "repo_url": cfg.get("repo") or "",
        "product_repo": cfg.get("repo") or "",
        "trl": cfg.get("trl") or "",
        "trl_confidence": "pack",
        "data_status": "واقعی",
        "article_status": status,
        "journal_url": cfg.get("portal") or "",
        "performer": AUTHOR_EN,
        "original_performer": AUTHOR,
        "author": AUTHOR_EN,
        "correction_outcome": "user in registration / do not agent-submit",
        "next_action": f"در دست ثبت توسط کاربر · pack `{cfg.get('pack','')}` · MS# {MS_PENDING}",
        "action_owner_stage": f"{EXEC} / in_registration_user",
        "last_status_change": f"{DATE} Asia/Tehran",
        "evidence_id": cfg["id"],
        "handled": "انجام‌شده",
        "correction_owner": EXEC,
        "pending": False,
        "note": cfg.get("note") or f"ثبت در جریان توسط کاربر {DATE}",
        "sources": ["library_pack", "user_queue_cleanup_dec15"],
    }


def write_xlsx(rows: list[dict], path: Path) -> Counter:
    import sys

    sys.path.insert(0, str(ROOT))
    from agent.articles_registry_xlsx import write_xlsx as official_write

    official_write(rows, path)
    return Counter(r.get("article_status") or "" for r in rows)
    headers = [  # pragma: no cover — legacy writer kept only as unreachable fallback shape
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
    order = [STATUS_REVIEW, STATUS_AWAITING, STATUS_IN_REG, STATUS_CHANGE, STATUS_TECH]
    rr = 3
    for status in order:
        summary[f"A{rr}"] = status
        summary[f"B{rr}"] = counts.get(status, 0)
        fill = STATUS_FILLS.get(status)
        if fill:
            summary[f"A{rr}"].fill = fill
            summary[f"B{rr}"].fill = fill
        rr += 1
    for status, n in counts.most_common():
        if status not in order:
            summary[f"A{rr}"] = status
            summary[f"B{rr}"] = n
            rr += 1
    summary[f"A{rr}"] = "جمع"
    summary[f"B{rr}"] = len(rows)
    summary[f"A{rr + 2}"] = "به‌روزرسانی"
    summary[f"B{rr + 2}"] = NOW_TEHRAN
    summary[f"A{rr + 3}"] = "منبع"
    summary[f"B{rr + 3}"] = (
        "queue cleanup + Gmail audit 2026-12-15; author محمد پارسا سهرابی"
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
            r.get("author") or r.get("performer") or AUTHOR_EN,
            r.get("correction_outcome"),
            r.get("next_action"),
            r.get("action_owner_stage"),
            r.get("last_status_change"),
            r.get("evidence_id") or r.get("reg") or r.get("id"),
            r.get("handled"),
            r.get("correction_owner"),
            r.get("correction_task_id"),
            r.get("correction_task_status") or r.get("task_status"),
        ]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(i, c, v)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if c == 6:
                fill = STATUS_FILLS.get(str(v or ""))
                if fill:
                    cell.fill = fill
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return counts


def apply_gmail(row: dict, upd: dict) -> None:
    row["article_status"] = upd["status"]
    if upd.get("reg"):
        row["reg"] = upd["reg"]
        row["evidence_id"] = upd["reg"]
    if upd.get("journal"):
        row["journal"] = upd["journal"]
    if upd.get("portal"):
        row["journal_url"] = upd["portal"]
    if upd.get("title"):
        row["title"] = upd["title"]
    row["last_status_change"] = f"{upd.get('date', DATE)} Asia/Tehran"
    row["next_action"] = upd.get("action") or row.get("next_action")
    note = upd.get("evidence") or ""
    row["correction_outcome"] = (
        "gmail audit dec15 · " + (upd.get("action") or "update")
    )
    row["action_owner_stage"] = f"{EXEC} / gmail_audit_dec15"
    row["handled"] = "انجام‌شده"
    row["note"] = note
    sources = list(row.get("sources") or [])
    if "gmail_dec15" not in sources:
        sources.append("gmail_dec15")
    row["sources"] = sources


def main() -> int:
    rows_path = DATA / "articles_registry_rows.json"
    reg_path = DATA / "articles_registration_status.json"
    email_path = DATA / "articles_email_status.json"
    overlay_path = DATA / "articles_tracker_gmail_overlay.json"
    xlsx_path = ROOT / "exports" / "articles" / "latest.xlsx"

    doc = json.loads(rows_path.read_text(encoding="utf-8"))
    rows: list[dict] = doc.get("rows") or []
    by_id = {str(r.get("id")): r for r in rows if r.get("id")}

    added = 0
    marked_in_reg = 0

    # JOB1: ensure NEW-22 + Persian7 rows exist and leave awaiting queue
    for cfg in NEW22 + PERSIAN7:
        rid = cfg["id"]
        aliases = [rid] + list(cfg.get("aliases") or [])
        existing = None
        for aid in aliases:
            if aid in by_id:
                existing = by_id[aid]
                break
        if existing is None:
            row = _base_row(cfg, STATUS_IN_REG)
            rows.append(row)
            by_id[rid] = row
            added += 1
            marked_in_reg += 1
        else:
            # Only move awaiting / pack_ready into in-registration; Gmail may upgrade later
            if existing.get("article_status") in {STATUS_AWAITING, STATUS_IN_REG, "", None}:
                existing["article_status"] = STATUS_IN_REG
                existing["last_status_change"] = f"{DATE} Asia/Tehran"
                existing["next_action"] = (
                    f"در دست ثبت توسط کاربر · pack `{cfg.get('pack','')}` · MS# {MS_PENDING}"
                )
                existing["action_owner_stage"] = f"{EXEC} / in_registration_user"
                existing["correction_outcome"] = "user in registration / do not agent-submit"
                existing["handled"] = "انجام‌شده"
                if cfg.get("journal"):
                    existing["journal"] = cfg["journal"]
                if cfg.get("portal"):
                    existing["journal_url"] = cfg["portal"]
                if cfg.get("title") and (
                    not existing.get("title") or len(str(existing.get("title"))) < 20
                ):
                    existing["title"] = cfg["title"]
                marked_in_reg += 1

    # JOB2: Gmail overrides
    gmail_applied = 0
    for rid, upd in GMAIL_UPDATES.items():
        if rid in by_id:
            apply_gmail(by_id[rid], upd)
            gmail_applied += 1
        elif upd.get("create_if_missing"):
            row = _base_row(
                {
                    "id": rid,
                    "title": upd.get("title") or rid,
                    "journal": upd.get("journal") or "",
                    "portal": upd.get("portal") or "",
                    "pack": "gmail-only",
                },
                upd["status"],
            )
            apply_gmail(row, upd)
            rows.append(row)
            by_id[rid] = row
            added += 1
            gmail_applied += 1

    counts = Counter(r.get("article_status") or "" for r in rows)
    doc["rows"] = rows
    doc["updated"] = NOW_TEHRAN
    doc["count"] = len(rows)
    doc["status_counts"] = dict(counts)
    doc["queue_cleanup_gmail_audit_dec15"] = {
        "date": DATE,
        "author": AUTHOR,
        "new22_and_persian_added": added,
        "marked_in_registration": marked_in_reg,
        "gmail_updates_applied": gmail_applied,
        "ready_to_submit_library_queue": 0,
        "note": (
            "Prepared packs removed from awaiting/ready queue. "
            "Gmail-confirmed submissions → ثبت شده و در انتظار داوری; "
            "rejects needing new host → change-journal / tech-reject."
        ),
    }
    rows_path.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Registration status append for confirmed MS#
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    registered = reg.setdefault("registered", [])
    existing_keys = {
        str(x.get("key") or x.get("id") or x.get("reg") or "") for x in registered
    }
    reg_added = 0
    for rid, upd in GMAIL_UPDATES.items():
        if upd.get("status") != STATUS_REVIEW:
            continue
        ms = upd.get("reg") or ""
        if not ms or ms == MS_PENDING:
            continue
        key = f"gmail-dec15-{ms}"
        if key in existing_keys or ms in existing_keys:
            continue
        registered.append(
            {
                "id": ms,
                "key": key,
                "product_row_id": rid,
                "journal": upd.get("journal"),
                "portal": upd.get("portal"),
                "status": "registered_do_not_resubmit",
                "submitted_local": f"{upd.get('date', DATE)}T12:00",
                "note": upd.get("evidence"),
                "ms": ms,
            }
        )
        existing_keys.add(key)
        reg_added += 1
    reg["updated"] = NOW_ISO
    reg["gmail_audit_dec15"] = {
        "date": DATE,
        "entries_added": reg_added,
        "gmail_updates": gmail_applied,
    }
    reg_path.write_text(
        json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Email status evidence append
    email = json.loads(email_path.read_text(encoding="utf-8")) if email_path.exists() else {}
    evidence = email.setdefault("evidence", [])
    seen_regs = {str(e.get("reg")) for e in evidence}
    for rid, upd in GMAIL_UPDATES.items():
        ms = upd.get("reg") or rid
        if ms in seen_regs:
            # refresh note
            for e in evidence:
                if str(e.get("reg")) == ms:
                    e["note"] = (e.get("note") or "") + f" | gmail audit {DATE}: {upd.get('evidence')}"
                    e["date"] = upd.get("date", DATE)
                    break
            continue
        stage = {
            STATUS_REVIEW: "review",
            STATUS_CHANGE: "rejected_change_journal",
            STATUS_TECH: "rejected",
            STATUS_EDITORIAL: "rejected",
            STATUS_DESK: "rejected",
            STATUS_TRANSFER: "transfer",
            STATUS_RETURNED: "author_corrections",
            STATUS_AWAITING: "author_corrections",
            STATUS_IN_REG: "in_registration",
        }.get(upd["status"], "update")
        evidence.append(
            {
                "reg": ms,
                "subject": upd.get("evidence") or rid,
                "bucket": "todo"
                if upd["status"]
                in {
                    STATUS_CHANGE,
                    STATUS_TECH,
                    STATUS_EDITORIAL,
                    STATUS_DESK,
                    STATUS_TRANSFER,
                    STATUS_RETURNED,
                    STATUS_AWAITING,
                }
                else "done",
                "stage": stage,
                "from": "gmail-audit-dec15",
                "date": upd.get("date", DATE),
                "note": upd.get("action"),
                "product_row_id": rid,
            }
        )
        seen_regs.add(ms)
    email["updated"] = NOW_TEHRAN
    email["email"] = "oil.ms.sohrabi@gmail.com"
    email_path.write_text(
        json.dumps(email, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    overlay = {
        "updated": NOW_TEHRAN,
        "gmail_account": "oil.ms.sohrabi@gmail.com",
        "policy": "manual_gmail_mcp_audit_dec15",
        "status_counts": dict(counts),
        "updates": [
            {
                "id": rid,
                "status": u["status"],
                "reg": u.get("reg"),
                "evidence": u.get("evidence"),
                "action": u.get("action"),
            }
            for rid, u in GMAIL_UPDATES.items()
        ],
        "contradictions": [
            "adwr-jhe (HYDROL91215) AND adwr-streamflow (WRENG-8097) both live — MUTEX",
            "spe-routing: GEOEN47946 live AND NETJOURNAL-D-26-02676 rejected (dual/wrong host)",
            "omicsguard CIBM-D-26-08575 rejected for simultaneous submission",
            "quantumbench pack target Quantum but Gmail host COMPHY-D-26-01713",
            "telecare pack target JMS but Gmail host CIBM-D-26-08576",
            "eign-methanol pack target CEJ but Gmail host CHERD",
            "ccus/applied_energy_elsevier share JCLEPRO-D-26-42794",
        ],
    }
    overlay_path.write_text(
        json.dumps(overlay, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    write_xlsx(rows, xlsx_path)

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
                "added_rows": added,
                "marked_in_registration": marked_in_reg,
                "gmail_updates_applied": gmail_applied,
                "registration_entries_added": reg_added,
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
