#!/usr/bin/env python3
"""Mark 3 Persian medical second papers as in registration (user, 2026-12-15).

User registered on 2026-12-15 Asia/Tehran:
  - EpiWatch → KhSH dm2026 / DMCE03 (pack 4)
  - EduSim → AIMCNFE04 (pack 5)
  - DrugTrace → MedLife 2027 (pack 6)

Same status path as PERSIAN7 / 1-NEW-22 in
scripts/sync_queue_cleanup_gmail_audit_dec15.py. Leaves English
docs/articles/2-NEW-DEC15/{epi-watch,edu-sim,drug-trace} packs untouched
(still unregistered journal drafts). No portal Submit; no outbound email.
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
STATUS_TECH = "به دلیل فقدان بعد فنی رد شده است"

STATUS_FILLS = {
    STATUS_REVIEW: PatternFill("solid", fgColor="C6EFCE"),
    STATUS_AWAITING: PatternFill("solid", fgColor="FFF2CC"),
    STATUS_IN_REG: PatternFill("solid", fgColor="DDEBF7"),
    STATUS_CHANGE: PatternFill("solid", fgColor="FCE4D6"),
    STATUS_TECH: PatternFill("solid", fgColor="F8CBAD"),
}

# Persian medical second papers registered by user 15 Dec 2026.
PERSIAN_MEDICAL3 = [
    {
        "id": "fa-dmce03-epiwatch",
        "title": (
            "ارزیابی مقایسه‌ای آشکارسازهای انحراف فصلی برای هشدار سندرمیک بیماری "
            "شبه‌آنفلوآنزا روی دادهٔ عمومی FluView: پروتکل‌های زمانی–جغرافیایی و "
            "شکاف انتقال منطقه‌ای (EpiWatch / DMCE03)"
        ),
        "journal": "DMCE03 — سومین همایش ملی هوش مصنوعی و داده کاوی در علوم زیستی",
        "portal": "https://conf.khsh.iau.ir/dm2026/fa",
        "pack": "docs/medical-articles/4-epiwatch-khsh-dm2026",
        "repo": "https://github.com/parsasohrab1/inno-medical-epi-watch",
        "aliases": ["epiwatch-dm2026", "fa-epiwatch-khsh"],
    },
    {
        "id": "fa-aimcnfe04-edusim",
        "title": (
            "هوش مصنوعی در آموزش پزشکی: ارزیابی سطح بلوغ ۵ شبیه‌ساز EduSim برای "
            "بازخورد مفهومی روی بانک‌های عمومی MedQA و PubMedQA (AIMCNFE04)"
        ),
        "journal": "AIMCNFE04 — چهارمین کنفرانس بین‌المللی پزشکی و هوش مصنوعی در ارتقای سلامت",
        "portal": "https://aimcnf.ir",
        "pack": "docs/medical-articles/5-edusim-aimcnfe04",
        "repo": "https://github.com/parsasohrab1/inno-medical-edu-sim",
        "aliases": ["edusim-aimcnfe04", "fa-edusim-aimcnf"],
    },
    {
        "id": "fa-medlife2027-drugtrace",
        "title": (
            "رتبه‌بندی کوتاه‌مدت ریسک ماندگاری کمبود دارو در فهرست‌های عمومی FDA "
            "برای پشتیبانی تصمیم کمیته‌های دارو و درمان: ارزیابی میان‌رشته‌ای نمونه "
            "اولیه DrugTrace (MedLife 2027)"
        ),
        "journal": "MedLife2027 — اولین کنگره بین‌المللی علوم میان‌رشته‌ای",
        "portal": "https://medlife2027.ir/",
        "pack": "docs/medical-articles/6-drugtrace-medlife2027",
        "repo": "https://github.com/parsasohrab1/inno-medical-drug-trace",
        "aliases": ["drugtrace-medlife2027", "fa-drugtrace-medlife"],
    },
]


def _base_row(cfg: dict, status: str) -> dict:
    return {
        "id": cfg["id"],
        "reg": "",
        "title": cfg["title"],
        "journal": cfg["journal"],
        "repo_url": cfg.get("repo") or "",
        "product_repo": cfg.get("repo") or "",
        "trl": cfg.get("trl") or "5",
        "trl_confidence": "pack",
        "data_status": "واقعی",
        "article_status": status,
        "journal_url": cfg.get("portal") or "",
        "performer": AUTHOR_EN,
        "original_performer": AUTHOR,
        "author": AUTHOR_EN,
        "correction_outcome": "user in registration / do not agent-submit",
        "next_action": (
            f"در دست ثبت توسط کاربر · pack `{cfg.get('pack', '')}` · MS# {MS_PENDING}"
        ),
        "action_owner_stage": f"{EXEC} / in_registration_user",
        "last_status_change": f"{DATE} Asia/Tehran",
        "evidence_id": cfg["id"],
        "handled": "انجام‌شده",
        "correction_owner": EXEC,
        "pending": False,
        "note": (
            f"ثبت در جریان توسط کاربر {DATE} (مقالهٔ دوم پزشکی فارسی؛ "
            "خارج از صف آمادهٔ ثبت)"
        ),
        "sources": ["library_pack", "user_persian_medical_second_dec15"],
    }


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
        "persian medical second papers in-registration 2026-12-15; "
        "author محمد پارسا سهرابی"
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


def main() -> int:
    rows_path = DATA / "articles_registry_rows.json"
    reg_path = DATA / "articles_registration_status.json"
    xlsx_path = ROOT / "exports" / "articles" / "latest.xlsx"

    doc = json.loads(rows_path.read_text(encoding="utf-8"))
    rows: list[dict] = doc.get("rows") or []
    by_id = {str(r.get("id")): r for r in rows if r.get("id")}

    added = 0
    marked = 0
    for cfg in PERSIAN_MEDICAL3:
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
            marked += 1
            continue

        # Move awaiting / pack_ready / empty into in-registration.
        st = existing.get("article_status")
        if st in {
            STATUS_AWAITING,
            STATUS_IN_REG,
            "",
            None,
            "pack_ready",
            "ready to register",
        } or (isinstance(st, str) and st.startswith("pack_ready")):
            existing["article_status"] = STATUS_IN_REG
            existing["last_status_change"] = f"{DATE} Asia/Tehran"
            existing["next_action"] = (
                f"در دست ثبت توسط کاربر · pack `{cfg.get('pack', '')}` · MS# {MS_PENDING}"
            )
            existing["action_owner_stage"] = f"{EXEC} / in_registration_user"
            existing["correction_outcome"] = "user in registration / do not agent-submit"
            existing["handled"] = "انجام‌شده"
            existing["pending"] = False
            if cfg.get("journal"):
                existing["journal"] = cfg["journal"]
            if cfg.get("portal"):
                existing["journal_url"] = cfg["portal"]
            if cfg.get("repo"):
                existing["product_repo"] = cfg["repo"]
                existing["repo_url"] = cfg["repo"]
            if cfg.get("title"):
                existing["title"] = cfg["title"]
            sources = list(existing.get("sources") or [])
            if "user_persian_medical_second_dec15" not in sources:
                sources.append("user_persian_medical_second_dec15")
            existing["sources"] = sources
            marked += 1

    counts = Counter(r.get("article_status") or "" for r in rows)
    doc["rows"] = rows
    doc["updated"] = NOW_TEHRAN
    doc["count"] = len(rows)
    doc["status_counts"] = dict(counts)
    doc["persian_medical_second_in_reg_dec15"] = {
        "date": DATE,
        "author": AUTHOR,
        "ids": [c["id"] for c in PERSIAN_MEDICAL3],
        "added_rows": added,
        "marked_in_registration": marked,
        "ready_to_submit_queue": "removed (status → in registration)",
        "note": (
            "EpiWatch/DM2026, EduSim/AIMCNFE04, DrugTrace/MedLife 2027 "
            "Persian packs registered by user 15 Dec 2026; leave ready queue."
        ),
    }
    rows_path.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    registered = reg.setdefault("registered", [])
    existing_keys = {
        str(x.get("key") or x.get("id") or x.get("reg") or "") for x in registered
    }
    reg_added = 0
    for cfg in PERSIAN_MEDICAL3:
        key = f"user-in-reg-dec15-{cfg['id']}"
        if key in existing_keys or cfg["id"] in existing_keys:
            continue
        registered.append(
            {
                "id": cfg["id"],
                "key": key,
                "product_row_id": cfg["id"],
                "journal": cfg["journal"],
                "portal": cfg.get("portal"),
                "pack": cfg["pack"],
                "status": "in_registration_user",
                "submitted_local": f"{DATE}T12:00",
                "title": cfg["title"],
                "note": (
                    f"ثبت توسط کاربر {DATE} (مقالهٔ دوم پزشکی فارسی). "
                    f"MS# {MS_PENDING}. Do not agent-submit."
                ),
                "ms": MS_PENDING,
            }
        )
        existing_keys.add(key)
        reg_added += 1
    reg["updated"] = NOW_ISO
    reg["persian_medical_second_in_reg_dec15"] = {
        "date": DATE,
        "entries_added": reg_added,
        "ids": [c["id"] for c in PERSIAN_MEDICAL3],
    }
    reg_path.write_text(
        json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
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
                "marked_in_registration": marked,
                "registration_entries_added": reg_added,
                "status_counts": dict(counts),
                "xlsx": str(xlsx_path),
                "ids": [c["id"] for c in PERSIAN_MEDICAL3],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
