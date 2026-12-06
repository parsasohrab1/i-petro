"""Put the open Qatar pilot and startup-capital tasks on the shared board.

Members read market/data/pool. Claiming or assigning a task removes that row and
creates one BPMS task. A task that was already taken is not put back.
Checked against the program pages on 2026-12-05. Closed QRDI challenges are not
listed as open calls; only a watch task is.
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
        "id": "qa-qstp-accelerate-2026",
        "kind": "accelerator",
        "priority": "high",
        "due": "2026-12-18",
        "deadline_fa": "۱۸ دسامبر ۲۰۲۶",
        "title": "QSTP Accelerate — آماده‌سازی درخواست مسیر General تا ۱۸ دسامبر ۲۰۲۶",
        "investor": "Qatar Science & Technology Park",
        "investor_id": "qatar-science-and-technology-park",
        "product": "digital-twine-gas-turbine",
        "product_fa": "دوقلوی دیجیتال توربین گاز؛ فقط اگر شواهد MVP برای مسیر General کافی باشد",
        "country": "Qatar",
        "channel": "https://qstp.qa/programs/accelerate/",
        "support": "اسپرینت ۳۰روزه حضوری در دوحه (حدود ۷۵ تیم) و سپس ۴ ماه Accelerate برای ۲۰ استارتاپ، با دسترسی به پایلوت، مشتری و سرمایه‌گذار. ورود به Accelerate در ازای خدمات غیرنقدی ۱.۵٪ سهام دارد. مبلغ نقدی در صفحه برنامه منتشر نشده است.",
        "eligibility": "حداقل یک MVP و آمادگی استقرار در قطر. پذیرش از قطر و خارج. تم‌های این دوره EdTech، امنیت غذایی، FinTech و General است. انرژی صنعتی در تم‌های نام‌برده نیست و فقط از مسیر General قابل بررسی است. واجد شرایط بودن این شرکت هنوز تأیید نشده است.",
        "note": "صفحه رسمی در ۵ دسامبر ۲۰۲۶ می‌گوید Applications Open و مهلت ۱۸ دسامبر ۲۰۲۶ است. کار: مسیر General را انتخاب کنید، شواهد MVP و نتیجه قابل‌اندازه‌گیری دوقلوی دیجیتال توربین یا کمپرسور را جمع کنید، طرح پشتیبانی استقرار در دوحه را بنویسید و پیش‌نویس فرم را آماده کنید. ارسال نهایی فقط پس از بازبینی مدیر. از داخل سامانه درخواستی فرستاده نمی‌شود.",
    },
    {
        "id": "qa-qstp-incubate-may-2027",
        "kind": "accelerator",
        "priority": "normal",
        "due": "2027-03-01",
        "deadline_fa": "۱ مارس ۲۰۲۷ برای کوهورت مه",
        "title": "QSTP Incubate — درخواست Sprint برای کوهورت مه ۲۰۲۷",
        "investor": "Qatar Science & Technology Park",
        "investor_id": "qatar-science-and-technology-park",
        "product": "digital-twine-gas-turbine",
        "product_fa": "دوقلوی دیجیتال توربین گاز، مشروط به پروتوتایپ یا MVP و تعهد R&D در QSTP",
        "country": "Qatar",
        "channel": "https://qstp.qa/programs/incubate/",
        "support": "Sprint چهار هفته حضوری در دوحه؛ سه کوهورت در سال. مرحله Incubation هشت‌هفته‌ای فقط برای برگزیدگان Sprint است و برنامه پایلوت و ورود به بازار را شامل می‌شود. QSTP هنگام ورود به Incubation ۱.۵٪ سهام به‌صورت SAFE معوق می‌گیرد.",
        "eligibility": "شرکت علم‌وفناوری محلی یا بین‌المللی، تعهد تحقیق و توسعه در QSTP، تیم اجرایی، نیاز تأییدشده بازار، مدل کسب‌وکار، و پروتوتایپ یا MVP یا جهت فنی اعتبارسنجی‌شده. مهلت کوهورت ژانویه (۱ نوامبر ۲۰۲۶) گذشته است. پنجره باز، کوهورت مه است.",
        "note": "درخواست‌ها غلطان است و برای کوهورت بعدی بررسی می‌شود. کار: پرونده Sprint را تا پیش از ۱ مارس ۲۰۲۷ برای کوهورت مه آماده کنید، شامل پروتوتایپ، مدل کسب‌وکار و تعهد انجام R&D در QSTP. مرحله پایلوت فقط پس از قبولی در Sprint است. هیچ درخواستی ارسال نشده است.",
    },
    {
        "id": "qa-qdb-startup-qatar",
        "kind": "capital",
        "priority": "normal",
        "due": "2026-12-19",
        "deadline_fa": "مهلت تقویمی در صفحه رسمی نیست؛ فرم آنلاین باز است",
        "title": "Startup Qatar — پرونده جذب سرمایه START نزد QDB",
        "investor": "Qatar Development Bank",
        "investor_id": "qatar-development-bank",
        "product": "digital-twine-gas-turbine",
        "product_fa": "Gas Turbine Digital Twin & Predictive Maintenance",
        "country": "Qatar",
        "channel": "https://www.qdb.qa/en/financing-and-funding/equity-and-investment/startup-qatar-investment-program",
        "support": "START تا ۱.۱ میلیون دلار برای شروع در قطر. GROW تا ۵.۵ میلیون دلار فقط با دست‌کم ۳ سال عملیات، ثبات مالی و سابقه تأمین مالی. پرداخت مرحله‌ای طبق مایلستون. صفحه برنامه مشوق ثبت، ویزا، فضای کار و مسکن را هم نام برده است. درصد سهام در همان صفحه نیامده است.",
        "eligibility": "استارتاپ فناوری با رشد بالا. AI/ML و Energy Tech در بخش‌های اولویت هستند و فهرست بسته نیست. شرط برنامه، تأسیس یا گسترش عملیات در قطر است. مسیر GROW بدون شواهد ۳ سال عملیات پیشنهاد نمی‌شود. واجد شرایط بودن و TRL محصول تأیید نشده است.",
        "note": "کار: پروتوتایپ را با داده نماینده بسنجید، اثر روی دسترس‌پذیری و هزینه نگهداری را کمی کنید، مالکیت IP را مشخص کنید، پیچ‌دک و برنامه استقرار در قطر را آماده کنید و پیش‌نویس فرم QDB را بچینید. این تسک همان پرونده داخلی QDB است تا یک عضو آن را بردارد. تماسی گرفته نشده و فرمی فرستاده نشده است.",
    },
    {
        "id": "qa-qoi-watch",
        "kind": "pilot",
        "priority": "normal",
        "due": "2026-12-12",
        "deadline_fa": "فراخوان باز نیست؛ بازبینی هفتگی",
        "title": "QRDI Open Innovation — پایش موج بعدی پایلوت قطر",
        "investor": "Qatar Research, Development and Innovation Council",
        "investor_id": "qatar-research-development-and-innovation-council",
        "product": "",
        "product_fa": "بعد از باز شدن چالش انتخاب می‌شود؛ چالش‌های بسته محصول جدا نمی‌گیرند",
        "country": "Qatar",
        "channel": "https://qoi.qrdi.org.qa/web/en/challenges",
        "support": "الگوی چالش‌های قبلی تا ۱۰۰ هزار دلار برای توسعه و پایلوت، به‌همراه داده و سایت آزمایش بوده است. این رقم برای موج بعدی تضمین نشده و الآن چالشی باز نیست.",
        "eligibility": "پورتال در ۵ دسامبر ۲۰۲۶ صفر برنامه زنده و ۱۱ برنامه بسته‌شده نشان می‌دهد. استارتاپ، SME و شرکت می‌توانند در موج بعدی پیشنهاد بدهند. این تسک مجوز پیگیری چالش بسته‌شده نیست.",
        "note": "در پورتال ثبت‌نام کنید و هر هفته Live programs را ببینید. اگر چالشی در انرژی، آب، لجستیک یا صنعت باز شد، همان روز یک تسک جدا روی میز قطر بسازید و محصول متناسب را نام ببرید. برای چالش‌های با مهلت آوریل ۲۰۲۶ پیشنهاد نفرستید.",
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
                "src": "qatar-open",
                "created_by": "qatar-open",
                "created": NOW,
                "updated": NOW,
            }
            c.execute(
                "INSERT INTO docs (path, parent, id, data, updated_by) VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (path) DO UPDATE SET data = EXCLUDED.data, updated = now(), updated_by = EXCLUDED.updated_by",
                (path, "market/data/pool", item["id"], Jsonb(data), "qatar-open"),
            )
            written += 1
    print(f"qatar pool: {written} written, {skipped} already taken")


if __name__ == "__main__":
    main()
