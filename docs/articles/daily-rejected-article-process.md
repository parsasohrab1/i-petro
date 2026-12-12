# فرآیند روزانه پیگیری مقالات رد/اصلاح‌شده

این سند مشخصات عملیاتی + پیاده‌سازی داخل `i-petro` است. مخاطب: پارسا و ایجنت‌های Cursor.

وضعیت زندهٔ هماهنگی: [`docs/state.md`](../state.md).

## هدف

هر روز، بدون درخواست دستی کاربر، **نسخه کامل**:

1. وضعیت مقالات را از **Gmail** (`oil.ms.sohrabi@gmail.com`) و **پورتال ژورنال** (ورود واقعی با computer use) بازبینی کند.
2. لایه‌های وضعیت iPetro را به‌روز کند (منبع حقیقت واحد) — با رعایت `audit_lock` تا وقتی mutateهای پورتال تأیید نشده‌اند.
3. برای هر مقالهٔ رد/نیازمند اصلاح: مسیر احیا (`scientific_upgrade_trl5` یا `journal_change`) و **تسک اصلاح برای همان انجام‌دهندهٔ اصلی**.
4. اکسل `exports/articles/latest.xlsx` و **همان محتوا در Google Sheet** (بازنویسی درجا، بدون نسخهٔ جدید) را به‌روز کند.
5. گزارش کامل روزانه بنویسد (شمارش وضعیت، Δ نسبت به دیروز، تسک‌های جدید/بسته per performer، موارد نیازمند ورودی کاربر) در PR و `data/articles_daily_report.json`.
6. اگر ورود مسدود بود: از کاربر رمز بخواهد (فقط روی دسکتاپ ایجنت؛ هرگز در چت/فایل/ریپو). **هرگز** بدون تأیید صریح mutate پورتال نکند.

## مالکیت فایل‌ها

| مالک | مسیرها |
|---|---|
| Audit / portal reconcile (#116/#118) | `data/articles_email_status.json`, `articles_registration_status.json`, `articles_worklist.json`, `articles_revive_queue.json`, `articles_portal_snapshot.json`, mirror در `ARTICLES.md` — **بازنویسی نکن** تا `audit_lock` OFF |
| Excel / correction tasks (#119) | `agent/articles_registry_xlsx.py`, `articles_correction_tasks.py`, `exports/articles/latest.xlsx`, `data/articles_registry_rows.json`, `data/articles_correction_tasks.json` |
| Daily tracker | overlay جیمیل، `articles_daily_*.json`, remediation queue، `articles_google_sheet.json`، docs، workflow، Automation prompt |

## منبع حقیقت

| لایه | مسیر |
|---|---|
| توضیح لایه‌ها | `ARTICLES.md` |
| صف کار / ایمیل / ثبت | تحت `audit_lock` فقط خواندنی |
| Overlay جیمیل ردیاب | `data/articles_tracker_gmail_overlay.json` |
| صف احیا | `data/articles_revive_queue.json` |
| اکسل | `exports/articles/latest.xlsx` (بازنویسی روزانه) |
| Google Sheet | `data/articles_google_sheet.json` → URL ثابت؛ overwrite in place |
| گزارش روزانه | `data/articles_daily_report.json` (+ `full_daily_summary`) |
| هماهنگی زنده | `docs/state.md` |

## Gmail

- برای هر REG: `subject:"<REG>" OR "<REG>"` — **بدون** `newer_than` / `after:`.
- اجرای روزانه فقط message idهای جدید را اضافه می‌کند (watermark per-reg؛ id مصنوعی برای پیام‌های بدون id).

## پورتال (computer use)

- Cursor Automation هر روز یک **Cloud Agent با desktop/browser پیش‌فرض** می‌سازد (نیازی به ابزار Browser در Tools picker نیست).
- Elsevier EM: magic-link / OTP از Gmail — فقط read-only مگر mutate از پیش تأیید شده در `mutate_actions_awaiting_user_confirm`.
- ASCE / JRNWRENG: رمز یک‌بار روی دسکتاپ؛ هرگز در git.
- Fallback بدون browser: GitHub Actions + snapshot/overlay موجود.

## فرمان اجرا

```bash
python -m agent articles-daily
python -m agent articles-daily --gmail-export path/to/dump.json
python -m agent articles-daily --revival-queue data/articles_revive_queue.json
python -m agent articles-daily --no-audit-lock   # فقط بعد از تأیید mutateها
python -m agent articles-daily --write-pack-stubs
```

## قوانین سخت ایمنی

- رمز پورتال/جیمیل/گوگل در `data/` یا git ممنوع است.
- `submit` / `withdraw` / `approve` / `decline` / `delete` بدون تأیید صریح کاربر ممنوع است.
- بستهٔ ارسال مجدد فقط branch+PR روی `articles-manuscripts`.

## جریان روزانه (کامل)

```
Gmail MCP (full-history / watermark)
   + computer-use EM magic-link (read-only)
        │
        ▼
python -m agent articles-daily
        │
        ├─ iPetro overlays + daily_report (+ full_daily_summary)
        ├─ overwrite exports/articles/latest.xlsx
        ├─ correction tasks (same original performer)
        ├─ overwrite Google Sheet in place (same tabs/columns)
        └─ Open/update PR + concise report (counts, Δ, tasks, user-input)
```

## زمان‌بندی

### ۱) Cursor Automation (اصلی)

| فیلد | مقدار |
|---|---|
| نام | Daily rejected articles tracker |
| URL | https://cursor.com/automations/558db564-00bc-42ee-a28f-824a89920806 |
| Id | `558db564-00bc-42ee-a28f-824a89920806` |
| Cron | `30 5 * * *` UTC = **09:00 Asia/Tehran** |
| Repo | `parsasohrab1/i-petro` |
| Tools | Open Pull Request · Memories · **Gmail MCP** · computer use (پیش‌فرض CA) |

Prompt (خلاصهٔ عملیاتی — متن کامل در UI Automation ذخیره شده):

```text
You are the daily rejected-articles tracker for parsasohrab1/i-petro.

1) Gmail MCP (oil.ms.sohrabi@gmail.com): full-history per REG; watermarks after first run.
2) Computer use / desktop browser: Elsevier EM magic-link via Gmail (read-only).
   ASCE/JRNWRENG: pending password on desktop once; never store secrets in git.
   No submit/withdraw/approve/decline/delete unless pre-approved for that article.
3) Run: python -m agent articles-daily
   Overwrite exports/articles/latest.xlsx + correction tasks (same performer).
4) Overwrite in place the Google Sheet titled "iPetro Articles Registry (daily)"
   (URL/ID in data/articles_google_sheet.json and Memories) — same sheets as Excel
   (خلاصه + رجیستری مقالات) including اقدام لازم / مسئول اصلاح / شناسه تسک / وضعیت تسک.
5) Write full_daily_summary into the PR body and data/articles_daily_report.json:
   status counts, deltas vs previous run, new/closed tasks per performer, needs_user_input.
6) Open/update PR with tracker-owned files; respect audit_lock.
7) Report Excel path + Google Sheet URL in the run summary.

Fallback: if computer use fails, still run Gmail + articles-daily from repo state.
GitHub Actions .github/workflows/daily-articles.yml remains offline fallback.
Never persist credentials in the repository.
```

### ۲) GitHub Actions (fallback)

`.github/workflows/daily-articles.yml` — cron `0 5 * * *` UTC. بدون browser زنده؛ commit خروجی‌های tracker.

## پیاده‌سازی

| قطعه | مسیر |
|---|---|
| Tracker | `agent/articles_daily.py` |
| Credential gate | `agent/articles_credentials.py` |
| Revival / TRL5 | `agent/articles_remediate.py` |
| Excel registry | `agent/articles_registry_xlsx.py` |
| Correction tasks | `agent/articles_correction_tasks.py` |
| Google Sheet pointer | `data/articles_google_sheet.json` |
| CLI | `python -m agent articles-daily` |
| CI schedule | `.github/workflows/daily-articles.yml` |
| Cursor Automation | `558db564-00bc-42ee-a28f-824a89920806` |
| تست | `tests/test_articles_daily.py`, `tests/test_articles_registry_xlsx.py`, `tests/test_articles_correction_tasks.py` |
