#!/usr/bin/env python3
"""Mark Batch-B retargeted Q1 fee-free packs in i-petro registry + Excel.

Uses precise row IDs only (no broad title matching) so sibling energy
retargets and unrelated BiB/GEOEN rows are preserved.

No portal Submit. Overwrites exports/articles/latest.xlsx in place.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEHRAN = ZoneInfo("Asia/Tehran")
NOW_TEHRAN = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M Asia/Tehran")
NOW_ISO = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")
EXEC = "AI agent (Cursor)"

# Precise ID → patch (do not use broad substring matching)
UPDATES: dict[str, dict] = {
    "p_healthinfo": {
        "journal": "International Journal of Medical Informatics (subscription / no APC)",
        "portal": "https://www.editorialmanager.com/ijmi/",
        "pack": "retargeted-q1/healthinfo/برای-ثبت",
        "trl": "TRL 4 software/methods (unit tests; no clinical claims)",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · replaced BMC MIDM APC",
    },
    "p_ioch": {
        "journal": "Computer Methods and Programs in Biomedicine (subscription / no APC)",
        "portal": "https://www.editorialmanager.com/cmpb/",
        "pack": "retargeted-q1/ioch/برای-ثبت",
        "trl": "Software TRL 4–5 simulated only; clinical TRL 4",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · replaced SLAS Q2",
    },
    "AquiferGuard": {
        "journal": "Environmental Modelling & Software (subscription / no APC)",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "pack": "retargeted-q1/aquiferguard-jstars/برای-ثبت",
        "trl": "TRL4 — public CA DWR + TRE Altamira InSAR; site hold-out",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · replaced IEEE JSTARS; no dual EAAI Six-Month Groundwater",
    },
    "ASOC-D-26-22354": {
        "journal": "Environmental Modelling & Software (subscription / no APC)",
        "portal": "https://www.editorialmanager.com/envsoft/",
        "pack": "retargeted-q1/aquiferguard-jstars/برای-ثبت",
        "trl": "TRL4 — public CA DWR + TRE Altamira InSAR; site hold-out",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · ASOC reject → EMS (not JSTARS)",
    },
    "telecare-aiim": {
        "journal": "Journal of Medical Systems (subscription; decline Open Choice)",
        "portal": "https://www.editorialmanager.com/jmeds/",
        "pack": "retargeted-q1/telecare-bmcmi/برای-ثبت",
        "trl": "TRL4 synthetic validation only",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · replaced BMC MIDM; AIIM rejected",
    },
    "AIIM-D-26-07903": {
        "journal": "Journal of Medical Systems (subscription; decline Open Choice)",
        "portal": "https://www.editorialmanager.com/jmeds/",
        "pack": "retargeted-q1/telecare-bmcmi/برای-ثبت",
        "trl": "TRL4 synthetic validation only",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · AIIM reject → JMS",
    },
    "JMS-TeleCare": {
        "journal": "Journal of Medical Systems (subscription; decline Open Choice)",
        "portal": "https://www.editorialmanager.com/jmeds/",
        "pack": "retargeted-q1/telecare-bmcmi/برای-ثبت",
        "trl": "TRL4 synthetic validation only",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · complete/register JMS only",
    },
    "omicsguard": {
        "journal": "Computers in Biology and Medicine (subscription / no APC)",
        "portal": "https://www.editorialmanager.com/cbm/",
        "pack": "retargeted-q1/omicsguard-bib/برای-ثبت",
        "trl": "Methods/software framework — no new wet-lab proteomics",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · replaced BiB full-OA APC risk",
    },
    "pr-2026-011017": {
        "journal": "Computers in Biology and Medicine (subscription / no APC)",
        "portal": "https://www.editorialmanager.com/cbm/",
        "pack": "retargeted-q1/omicsguard-bib/برای-ثبت",
        "trl": "Methods/software framework — no new wet-lab proteomics",
        "outcome": "pack_ready",
        "note": "retargeted Q1 SUB-0 · JPR OOS → CBM",
    },
    "hqca-jmgm": {
        "journal": "Journal of Chemical Information and Modeling (subscription / no APC) — pending JMGM Sent Back user decision",
        "portal": "https://pubs.acs.org/journal/jcisd8",
        "pack": "retargeted-q1/hqca-jmgm/برای-ثبت",
        "trl": "Hybrid QC / RF stand-in conformal evidence — no wet-lab assay",
        "outcome": "pack_ready_pending_jmgm_user_decision",
        "note": "USER must abandon OR complete JMGM-D-26-03651 before JCIM",
    },
    "hqca-cibm": {
        "journal": "Journal of Chemical Information and Modeling (subscription / no APC) — pending JMGM Sent Back user decision",
        "portal": "https://pubs.acs.org/journal/jcisd8",
        "pack": "retargeted-q1/hqca-jmgm/برای-ثبت",
        "trl": "Hybrid QC / RF stand-in conformal evidence — no wet-lab assay",
        "outcome": "pack_ready_pending_jmgm_user_decision",
        "note": "USER must abandon OR complete JMGM Sent Back before JCIM",
    },
    "JMGM-D-26-03651": {
        "journal": "Journal of Chemical Information and Modeling (subscription / no APC) — pending JMGM Sent Back user decision",
        "portal": "https://pubs.acs.org/journal/jcisd8",
        "pack": "retargeted-q1/hqca-jmgm/برای-ثبت",
        "trl": "Hybrid QC / RF stand-in conformal evidence — no wet-lab assay",
        "outcome": "pack_ready_pending_jmgm_user_decision",
        "note": "USER DECISION: abandon JMGM Sent Back then JCIM, OR complete JMGM and skip JCIM",
    },
    "JMGM-HQCA": {
        "journal": "Journal of Chemical Information and Modeling (subscription / no APC) — pending JMGM Sent Back user decision",
        "portal": "https://pubs.acs.org/journal/jcisd8",
        "pack": "retargeted-q1/hqca-jmgm/برای-ثبت",
        "trl": "Hybrid QC / RF stand-in conformal evidence — no wet-lab assay",
        "outcome": "pack_ready_pending_jmgm_user_decision",
        "note": "USER DECISION required on JMGM Sent Back",
    },
    "wreng-8084": {
        "journal": "ASCE Journal of Water Resources Planning and Management (subscription / no APC) — ONE path; note WRENG-8084 Sent Back",
        "portal": "https://ascelibrary.org/journal/jwrmd5",
        "pack": "retargeted-q1/leakgraph-hydro/برای-ثبت",
        "trl": "Simulation-only BattLeDIM L-Town (not field)",
        "outcome": "pack_ready_one_path_asce_jwrpm",
        "note": "ONE path ASCE JWRPM; not Hydroinformatics; complete or abandon Sent Back",
    },
    "ENVSOFT-D-26-04512": {
        "journal": "ASCE Journal of Water Resources Planning and Management (subscription / no APC) — ONE path; note WRENG-8084 Sent Back",
        "portal": "https://ascelibrary.org/journal/jwrmd5",
        "pack": "retargeted-q1/leakgraph-hydro/برای-ثبت",
        "trl": "Simulation-only BattLeDIM L-Town (not field)",
        "outcome": "pack_ready_one_path_asce_jwrpm",
        "note": "ENVSOFT declined → ASCE JWRPM one path",
    },
}


def main() -> int:
    rows_path = DATA / "articles_registry_rows.json"
    doc = json.loads(rows_path.read_text(encoding="utf-8"))
    rows = doc.get("rows") or []
    matched = 0
    for r in rows:
        cfg = UPDATES.get(r.get("id"))
        if not cfg:
            continue
        matched += 1
        r["journal"] = cfg["journal"]
        r["journal_url"] = cfg["portal"]
        r["trl"] = cfg["trl"]
        r["correction_outcome"] = cfg["outcome"]
        r["next_action"] = (
            f"{cfg['outcome']} · register at {cfg['journal']} · pack `{cfg['pack']}` · {cfg['note']}"
        )
        r["action_owner_stage"] = "user register when ready (agent no portal Submit)"
        r["last_status_change"] = NOW_TEHRAN
        if r.get("article_status") not in {
            "ثبت شده و در انتظار داوری",
            "registered_do_not_resubmit",
        }:
            r["article_status"] = "در انتظار ثبت"
        r["handled"] = "انجام‌شده"
        r["correction_owner"] = EXEC
        r["pending"] = False

    doc["updated"] = NOW_ISO
    doc["count"] = len(rows)
    doc["status_counts"] = dict(Counter(r.get("article_status") for r in rows))
    doc["retargeted_q1_batch_b_dec13"] = {
        "updated": NOW_TEHRAN,
        "matched_ids": matched,
        "ids": sorted(UPDATES),
    }
    rows_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    reg_path = DATA / "articles_registration_status.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    reg["retargeted_q1_batch_b_dec13"] = {
        "updated": NOW_TEHRAN,
        "executor": EXEC,
        "matched_ids": matched,
        "user_decisions": [
            "hqca-jmgm: abandon OR complete JMGM-D-26-03651 Sent Back before JCIM",
            "leakgraph-hydro: complete OR abandon WRENG-8084 Sent Back — one ASCE path only",
        ],
    }
    reg["updated"] = NOW_ISO
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    art = ROOT / "ARTICLES.md"
    text = art.read_text(encoding="utf-8")
    marker = "### Retargeted Q1 fee-free Batch B (13 Dec 2026 Asia/Tehran)"
    block = (
        f"{marker}\n"
        f"- Executor: `{EXEC}`.\n"
        "- Seven packs: healthinfo→IJMI; ioch→CMPB; aquiferguard-jstars→EMS; "
        "telecare-bmcmi→JMS; omicsguard-bib→CBM; hqca-jmgm→JCIM (pending JMGM Sent Back); "
        "leakgraph-hydro→ASCE JWRPM (note WRENG-8084; one path).\n"
        "- Packs in `articles-manuscripts/retargeted-q1/<slug>/برای-ثبت`.\n"
        f"- Updated: {NOW_TEHRAN}.\n"
    )
    if marker in text:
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

    wb = Workbook()
    ws0 = wb.active
    ws0.title = "خلاصه"
    ws0.append(["شمارش وضعیت مقاله", None])
    ws0.append(["وضعیت", "تعداد"])
    for k, v in sorted(
        Counter(r.get("article_status") for r in rows).items(),
        key=lambda kv: (-kv[1], str(kv[0] or "")),
    ):
        ws0.append([k, v])
    ws0.append([])
    ws0.append(["به‌روزرسانی", NOW_TEHRAN])
    ws0.append(["Batch B retarget", "7 packs → Q1 SUB-0"])

    ws = wb.create_sheet("رجیستری مقالات")
    headers = doc.get("headers") or []
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(wrap_text=True)
    for r in rows:
        ws.append(
            [
                r.get("title"),
                r.get("journal"),
                r.get("repo_url"),
                r.get("trl"),
                r.get("data_status"),
                r.get("article_status"),
                r.get("journal_url"),
                r.get("performer") or "Mohammad Parsa Sohrabi",
                r.get("correction_outcome"),
                r.get("next_action"),
                r.get("action_owner_stage"),
                r.get("last_status_change"),
                r.get("evidence_id") or r.get("reg"),
                r.get("handled"),
                r.get("correction_owner"),
                r.get("correction_task_id"),
                r.get("correction_task_status"),
            ]
        )
    out = ROOT / "exports" / "articles" / "latest.xlsx"
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print("matched", matched, "rows", len(rows), "xlsx", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
