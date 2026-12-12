# فرآیند روزانه پیگیری مقالات رد/اصلاح‌شده

این سند مشخصات عملیاتی + پیاده‌سازی داخل `i-petro` است. مخاطب: پارسا و ایجنت‌های Cursor.

وضعیت زندهٔ هماهنگی: [`docs/state.md`](../state.md).

## هدف

هر روز، بدون درخواست دستی کاربر:

1. وضعیت همه مقالات رد/اصلاح‌شده را از **ایمیل پورتال** (`oil.ms.sohrabi@gmail.com`) و در صورت نیاز از **پورتال ژورنال** بازبینی کند.
2. همان لایه‌های وضعیت iPetro را به‌روز کند (منبع حقیقت واحد؛ فروشگاه جدا نسازیم) — با رعایت مالکیت worker ممیزی تا وقتی PR او merge نشده.
3. برای هر مقالهٔ ردشده: دلیل رد را از ایمیل بخواند و مسیر احیا را در صف ثبت کند:
   - **افزایش دانش فنی تا TRL5 و ثبت جدید** (`scientific_upgrade_trl5`)
   - یا **تغییر ژورنال** (`journal_change`) با ژورنال پیشنهادی + دلیل
4. اگر ورود مسدود بود: از کاربر نام‌کاربری/رمز بخواهد، **هرگز** رمز را در فایل/ریپو ذخیره نکند؛ و **هرگز** بدون تأیید صریح کاربر submit / withdraw / approve نکند.
5. رجیستری اکسل فارسی همه مقالات را فقط در `exports/articles/latest.xlsx` بازنویسی کند (بدون فایل تاریخ‌دار/نسخه‌دار) و مسیر را در خلاصهٔ اجرا/PR بنویسد. پوشهٔ محلی ویندوز کاربر از کلود در دسترس نیست.

## مالکیت فایل‌ها (تا اتمام پاس ممیزی)

| مالک | مسیرها |
|---|---|
| **Article status audit** (`cursor/articles-status-audit-dec12-3507`) | `data/articles_email_status.json`, `data/articles_registration_status.json`, `data/articles_worklist.json`, پاراگراف latest mirror در `ARTICLES.md` |
| **Daily tracker** (این کار) | کد، docs، workflow؛ overlay جیمیل `data/articles_tracker_gmail_overlay.json`؛ صف احیا/گزارش روزانه؛ **تا قبل از merge ممیزی این فایل‌های وضعیت را نمی‌نویسد** |

## منبع حقیقت (i-petro)

| لایه | مسیر |
|---|---|
| توضیح لایه‌ها | `ARTICLES.md` |
| صف کار | `data/articles_worklist.json` (مالک: ممیزی تا PR او) |
| وضعیت ایمیل | `data/articles_email_status.json` (مالک: ممیزی تا PR او) |
| ثبت‌نام‌ها | `data/articles_registration_status.json` (مالک: ممیزی تا PR او) |
| Overlay جیمیل ردیاب | `data/articles_tracker_gmail_overlay.json` |
| صف احیا از ممیزی | `data/articles_revive_queue.json` (PR #116) یا `--revival-queue PATH` |
| نگاشت محصول→ریپو | `data/articles_product_repo_map.json` |
| وضعیت اجرای روزانه | `data/articles_daily_state.json` |
| گزارش روزانه | `data/articles_daily_report.json` |
| صف اصلاح / احیا | `data/articles_remediation_queue.json` |
| اکسل رجیستری | `exports/articles/latest.xlsx` (بازنویسی روزانه؛ بدون نسخهٔ تاریخ‌دار) |
| مدل داده اکسل | `data/articles_registry_rows.json` |
| تسک اصلاح (همان انجام‌دهنده) | `data/articles_correction_tasks.json` (+ `worklist.correction_tasks` بعد از رفع audit_lock) |
| هماهنگی زنده | `docs/state.md` |

## Gmail — بدون پنجرهٔ تاریخی ثابت

- برای **هر** شناسهٔ manuscript، کل تاریخچهٔ صندوق جستجو می‌شود (`subject:"REG" OR "REG"`) — **بدون** `newer_than` / `after:` / «فقط از ۹ دسامبر».
- اجرای روزانه فقط message idهای **جدید** را به overlay اضافه می‌کند (watermark per-reg).
- خروجی ممیزی (تاریخچهٔ کامل) و `--revival-queue` ورودی اصلی صف احیا هستند.

## فرمان اجرا

```bash
python -m agent articles-daily
python -m agent articles-daily --gmail-export path/to/full_or_incremental_dump.json
python -m agent articles-daily --revival-queue path/from/audit_worker.json
python -m agent articles-daily --no-audit-lock   # فقط بعد از merge PR ممیزی
python -m agent articles-daily --write-pack-stubs
```

## قوانین سخت ایمنی

- رمز پورتال/جیمیل در `data/` یا git commit ممنوع است.
- `agent/articles_credentials.py` فقط env یا prompt حافظه‌ای می‌پذیرد.
- اکشن‌های `submit` / `withdraw` / `approve` / … بدون تأیید صریح کاربر (از طریق coordinator) ممنوع است؛ tracker خودش آن‌ها را اجرا نمی‌کند.
- بستهٔ ارسال مجدد فقط branch+PR روی `articles-manuscripts`.

## جریان روزانه

```
Gmail full-history per REG ──► overlay (+ watermark)
Audit status JSON (read-only until audit PR) ──► reconcile
Audit revival queue ──► track_mode split
        │
        ├─ revive → remediation_queue
        │     ├─ scientific_upgrade_trl5 → product repo TRL5 extracts → manuscripts PR
        │     └─ journal_change (+ optional also_trl5) → suggested journal → manuscripts PR
        ├─ portal_action → mutate_actions_awaiting_user_confirm (no auto-submit)
        └─ monitor → report only
```


## زمان‌بندی

### ۱) GitHub Actions

`.github/workflows/daily-articles.yml` — cron `0 5 * * *` UTC. بعد از merge #115 فعال می‌شود. فقط خروجی‌های tracker را commit می‌کند (نه فایل‌های مالک ممیزی).

### ۲) Cursor Automation (prompt)

نام: `Daily rejected articles tracker`  
Trigger: روزانه (مثلاً ۰۹:۰۰ Asia/Tehran)  
Repo: `parsasohrab1/i-petro`

```text
Run the daily rejected/remediated article process for i-petro.

1) Read docs/articles/daily-rejected-article-process.md and docs/state.md.
2) Source of truth is data/articles_*.json — do not create a parallel store.
3) Do NOT write data/articles_email_status.json, data/articles_registration_status.json,
   data/articles_worklist.json, or ARTICLES.md until the audit worker PR has merged
   (branch cursor/articles-status-audit-dec12-3507). Keep audit_lock ON until then.
4) Gmail (oil.ms.sohrabi@gmail.com): for EVERY known manuscript id, search the FULL mailbox
   history (no newer_than / after: window). Export messages to data/articles_gmail_export.json.
   Daily runs must only append new message ids; never truncate history to a fixed start date.
5) Prefer data/articles_revive_queue.json from the audit worker (PR #116). Run:
   python -m agent articles-daily --gmail-export data/articles_gmail_export.json --revival-queue data/articles_revive_queue.json
   Keep audit_lock ON until that audit PR has merged; then rebase this tracker onto main/audit.
6) For each rejected article, ensure the remediation queue records revival path:
   - scientific_upgrade_trl5 («افزایش دانش فنی تا TRL5 و ثبت جدید») with reject reason from email, or
   - journal_change («تغییر ژورنال») with suggested journal + reason.
7) If a portal login is blocked: ask the coordinator/user for username/password for that exact site;
   put credentials only in env for this run; never commit secrets; never submit/withdraw/approve
   without explicit user confirmation naming the article and action.
8) For TRL5 / journal-change jobs: prepare packs on articles-manuscripts via branch+PR only.
9) Regenerate the Persian Excel registry (openpyxl) via the daily command; overwrite ONLY
   exports/articles/latest.xlsx (never create dated/versioned xlsx files); also refresh
   data/articles_registry_rows.json. Include summary counts (4 statuses + per journal),
   tracking columns (اقدام لازم / مسئول / تاریخ تغییر / شواهد / رسیدگی), status colors,
   and correction-task columns (مسئول اصلاح / شناسه تسک / وضعیت تسک). State the path
   exports/articles/latest.xlsx in the run summary / PR / notification. Do not rely on the
   user's Windows clones path — cloud cannot write there.
10) For every rejected / journal-change / sent-back article: idempotently ensure a correction
    task assigned to the SAME original performer (نام انجام‌دهنده); close when registered.
    Write data/articles_correction_tasks.json; after audit_lock OFF also mirror onto worklist.
11) Commit tracker-owned outputs (overlay, daily_*.json, remediation_queue, exports/articles/,
    articles_registry_rows.json, articles_correction_tasks.json). Summarize status counts and
    tasks created per performer.
```

### ۳) جایگزین محلی

`python -m agent articles-daily` در Task Scheduler.

## پیاده‌سازی

| قطعه | مسیر |
|---|---|
| Tracker | `agent/articles_daily.py` |
| Credential gate | `agent/articles_credentials.py` |
| Revival / TRL5 | `agent/articles_remediate.py` |
| Excel registry | `agent/articles_registry_xlsx.py` → `exports/articles/` |
| Correction tasks | `agent/articles_correction_tasks.py` → `data/articles_correction_tasks.json` |
| CLI | `python -m agent articles-daily` |
| CI schedule | `.github/workflows/daily-articles.yml` |
| Cursor Automation | `558db564-00bc-42ee-a28f-824a89920806` (prompt in this doc) |
| تست | `tests/test_articles_daily.py`, `tests/test_articles_registry_xlsx.py`, `tests/test_articles_correction_tasks.py` |
