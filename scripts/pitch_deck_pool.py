"""Claimable tasks: build one investor pitch file per chosen product.

Iran and international programs share a file when the product is the same.
A task already taken is left alone.
"""
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from psycopg.types.json import Jsonb

from server import db, rules

NOW = datetime.now(timezone.utc).isoformat()

ITEMS = [
    {
        "id": "pitch-gas-turbine",
        "priority": "high",
        "due": "2026-12-18",
        "title": "ساخت فایل ارائه: دوقلوی دیجیتال توربین گازی",
        "investor": "سرمایه‌گذاران انرژی، بین‌الملل",
        "product": "gas_turbine",
        "product_fa": "دوقلوی دیجیتال و نگهداری پیش‌بینانه توربین گازی",
        "country": "international",
        "note": "این فایل برای سرمایه‌گذاران خارجی انرژی و نفت است: فهرست AI Investors با حوزه انرژی، SPARK امارات، Entrepreneurship World Cup عربستان، Omantel و Shell عمان، Startup Qatar و Free Electrons. یک فایل، چند مخاطب. نتیجه قابل‌اندازه‌گیری و محدودیت TRL4 را در فایل بنویسید. ارسال بیرونی از این تسک انجام نمی‌شود.",
    },
    {
        "id": "pitch-neuropredict",
        "priority": "high",
        "due": "2026-12-18",
        "title": "ساخت فایل ارائه: NeuroPredict-AI",
        "investor": "سرمایه‌گذاران سلامت، بین‌الملل",
        "product": "neuropredict",
        "product_fa": "NeuroPredict-AI – ارزیابی خطر آلزایمر و پارکینسون",
        "country": "international",
        "note": "این فایل برای سرمایه‌گذاران خارجی پزشکی است که تمرکزشان نانو یا کیت تشخیصی نیست. TRL5. ادعای تأیید بالینی ننویسید.",
    },
    {
        "id": "pitch-ipind",
        "priority": "normal",
        "due": "2026-12-21",
        "title": "ساخت فایل ارائه: IPIND نانوحامل",
        "investor": "سرمایه‌گذاران دارورسانی، بین‌الملل",
        "product": "ipind",
        "product_fa": "IPIND – طراحی هوشمند نانوحامل",
        "country": "international",
        "note": "فقط برای سرمایه‌گذارانی که در فهرست، فایل ارائه‌شان IPIND است. TRL4.",
    },
    {
        "id": "pitch-diagkits",
        "priority": "normal",
        "due": "2026-12-21",
        "title": "ساخت فایل ارائه: کیت‌های تشخیصی",
        "investor": "سرمایه‌گذاران تشخیص آزمایشگاهی، بین‌الملل",
        "product": "diagkits",
        "product_fa": "تحلیل هوشمند کیت‌های تشخیصی",
        "country": "international",
        "note": "فقط برای ردیف‌هایی که فایل ارائه‌شان کیت تشخیصی است. TRL5.",
    },
    {
        "id": "pitch-nuclear",
        "priority": "normal",
        "due": "2026-12-21",
        "title": "ساخت فایل ارائه: دوقلوی دیجیتال راکتور",
        "investor": "سرمایه‌گذاران هسته‌ای، بین‌الملل",
        "product": "nuclear",
        "product_fa": "دوقلوی دیجیتال و نگهداری پیش‌بینانه راکتور",
        "country": "international",
        "note": "برای سرمایه‌گذارانی که در فهرست، فایل ارائه‌شان دوقلوی راکتور است. TRL3. ادعای مجوز بهره‌برداری ننویسید.",
    },
    {
        "id": "pitch-iems",
        "priority": "high",
        "due": "2026-12-20",
        "title": "ساخت فایل ارائه: iEMS انرژی و کربن",
        "investor": "AUC مصر و سرمایه‌گذاران انرژی/کربن",
        "product": "iems",
        "product_fa": "iEMS – مدیریت انرژی، کربن و پایداری",
        "country": "international",
        "note": "فایل برای سرمایه‌گذاران کربن و انرژی و برای شتاب‌دهنده‌ی AUC. مشتری نام‌برده پتروشیمی خراسان است؛ آن را پایلوت تأییدنشده معرفی نکنید مگر سند قرارداد باشد. مهلت فهرست AUC تا ۲۹ دسامبر ۲۰۲۶ است.",
    },
    {
        "id": "pitch-process-twin",
        "priority": "high",
        "due": "2026-12-14",
        "title": "ساخت فایل ارائه: دوقلوی دیجیتال فرایند پتروشیمی",
        "investor": "REASON گلرنگ، ایران",
        "product": "process_twin",
        "product_fa": "دوقلوی دیجیتال فرایند پتروشیمی – ریفرمر متانول",
        "country": "Iran",
        "note": "فایل ارائه ایرانی برای پیگیری نتیجه‌ی جلسه REASON. دعوت به ارائه با دریافت سرمایه یکی نیست. اگر سرمایه‌گذار خارجی در فهرست، فایلش همین محصول است، همان فایل را استفاده کنید.",
    },
    {
        "id": "pitch-drugtrace",
        "priority": "high",
        "due": "2026-12-18",
        "title": "ساخت فایل ارائه: DrugTrace برای کوره زمستان",
        "investor": "AIIF · کوره زمستان، ایران",
        "product": "drugtrace",
        "product_fa": "DrugTrace – پیش‌بینی تقاضا و کمبود دارو",
        "country": "Iran",
        "note": "فایل ارائه ایرانی. مهلت ۳۰ آذر ۱۴۰۵. متن شش مسئله را بخوانید؛ اگر DrugTrace با هیچ‌کدام نمی‌خواند فایل را نفرستید و در نتیجه تسک بنویسید. هیچ درخواستی از این تسک ارسال نمی‌شود.",
    },
    {
        "id": "pitch-harir",
        "priority": "high",
        "due": "2026-12-12",
        "title": "ساخت فایل ارائه: HarirSmart برای MiraclePlus",
        "investor": "MiraclePlus · بهار ۲۰۲۷، بین‌الملل",
        "product": "harir",
        "product_fa": "HarirSmart – بهینه‌سازی آبگیری و خشک‌کن کاغذ",
        "country": "international",
        "note": "مهلت درخواست ۱۲ دسامبر ۲۰۲۶ ساعت ۲۰ به وقت پکن است. فایل، ویدئوی کوتاه و لینک محصول را آماده کنید. ارسال فقط پس از تأیید مدیر.",
    },
]


def main():
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL is required")
    db.init_schema()
    written = skipped = 0
    with db.pool().connection() as c:
        for item in ITEMS:
            path = "market/data/pool/" + item["id"]
            rules.split(path)
            taken = c.execute(
                "SELECT 1 FROM docs WHERE parent = 'tasks' AND data->>'pool_ref' = %s",
                (item["id"],),
            ).fetchone()
            if taken:
                skipped += 1
                continue
            data = {
                **item,
                "desc": item["note"],
                "kind": "pitch",
                "src": "pitch-deck",
                "created_by": "pitch-deck",
                "created": NOW,
                "updated": NOW,
            }
            c.execute(
                "INSERT INTO docs (path, parent, id, data, updated_by) VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (path) DO UPDATE SET data = EXCLUDED.data, updated = now(), updated_by = EXCLUDED.updated_by",
                (path, "market/data/pool", item["id"], Jsonb(data), "pitch-deck"),
            )
            written += 1
    print(f"pitch pool: {written} written, {skipped} already taken")


if __name__ == "__main__":
    main()
