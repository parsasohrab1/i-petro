# فرآیند روزانه پیگیری مقالات رد/اصلاح‌شده

این سند مشخصات عملیاتی + پیاده‌سازی داخل `i-petro` است. مخاطب: پارسا و ایجنت‌های Cursor.

## هدف

هر روز، بدون درخواست دستی کاربر:

1. وضعیت همه مقالات رد/اصلاح‌شده را از **ایمیل پورتال** (`oil.ms.sohrabi@gmail.com`) و در صورت نیاز از **پورتال ژورنال** بازبینی کند.
2. همان لایه‌های وضعیت iPetro را به‌روز کند (منبع حقیقت واحد؛ فروشگاه جدا نسازیم).
3. اگر مقاله نیاز به مدیریت تأخیر، تغییر ژورنال، یا ارتقای علمی داشت: به ریپوی محصول وصل شود، مسیر TRL5 را جلو ببرد، و محتوای فنی مورد نیاز ژورنال مقصد را استخراج کند تا بستهٔ ارسال مجدد در `articles-manuscripts` (شاخه + PR) آماده شود.
4. اگر ورود مسدود بود: از کاربر نام‌کاربری/رمز بخواهد، **هرگز** رمز را در فایل/ریپو ذخیره نکند، بعد از ورود ادامه دهد؛ و **هرگز** بدون تأیید صریح کاربر submit / withdraw / approve نکند.

## منبع حقیقت (i-petro)

| لایه | مسیر |
|---|---|
| توضیح لایه‌ها | `ARTICLES.md` |
| صف کار | `data/articles_worklist.json` |
| وضعیت ایمیل | `data/articles_email_status.json` |
| ثبت‌نام‌ها | `data/articles_registration_status.json` |
| ممیزی ردها | `data/articles_reject_audit.json` |
| نقشه دلایل رد | `data/articles_reject_reason_map.json` |
| سیاست اصلاح | `data/articles_reject_remediation_policy.json` |
| نگاشت محصول→ریپو | `data/articles_product_repo_map.json` |
| وضعیت اجرای روزانه | `data/articles_daily_state.json` |
| گزارش روزانه | `data/articles_daily_report.json` |
| صف اصلاح TRL5 | `data/articles_remediation_queue.json` |
| رجیستری داشبورد | `data/articles_export/article_registry.json` |
| آرشیو Word/PDF | ساب‌ماژول `articles/` → [articles-manuscripts](https://github.com/parsasohrab1/articles-manuscripts) |
| فهرست برداشت | `آدرس-برداشت-برای-ثبت.txt` داخل `articles-manuscripts` (در صورت نبود روی default branch باید ایجاد/پیدا شود) |

Worker موازی **Article status audit iPetro** همان فایل‌ها را در پاس اولیهٔ دستی پورتال به‌روز می‌کند. Tracker روزانه روی همین فایل‌ها کار می‌کند و تا پایان آن پاس، `audit_lock` را روشن نگه می‌دارد تا لاگین پورتال تکراری نشود.

## فرمان اجرا

```bash
# اجرای استاندارد روزانه (قفل ممیزی روشن = بدون لاگین موازی پورتال)
python -m agent articles-daily

# ادغام خروجی Gmail MCP / dump IMAP
python -m agent articles-daily --gmail-export data/articles_gmail_export.json

# بعد از اتمام پاس ممیزی پورتال
python -m agent articles-daily --no-audit-lock

# ساخت stub بستهٔ TRL5
python -m agent articles-daily --write-pack-stubs

# ادامه بعد از وارد کردن رمز فقط در env (ذخیره نمی‌شود)
export JOURNAL_PORTAL_<ID>_USER='...'
export JOURNAL_PORTAL_<ID>_PASSWORD='...'
python -m agent articles-daily --continue-portal <ID> --prompt-credentials
```

خروجی‌های مهم: `data/articles_daily_report.json`، `data/articles_remediation_queue.json`، در صورت نیاز `outputs/articles_remediation_stubs/`.

## قوانین سخت ایمنی

- رمز پورتال/جیمیل در `data/` یا git commit ممنوع است.
- `agent/articles_credentials.py` فقط env یا prompt حافظه‌ای می‌پذیرد.
- اکشن‌های `submit` / `withdraw` / `approve` / `confirm_pdf` / `transfer_accept` بدون `--user-confirm-action` خطا می‌دهند؛ خود tracker حتی با این فلگ هم آن‌ها را اجرا نمی‌کند — فقط مجوز را ثبت می‌کند تا انسان/ایجنت مرورگر با تأیید صریح ادامه دهد.
- بستهٔ ارسال مجدد فقط به صورت branch+PR روی `articles-manuscripts`؛ ثبت در پورتال دستی است.

## جریان روزانه (منطق)

```
Gmail evidence ──► articles_email_status.json
                         │
Worklist + registration + reject maps ──► reconcile
                         │
              ┌──────────┴──────────┐
              ▼                     ▼
     credential_requests     remediation_queue (TRL5)
     (اگر پورتال لازم است)   (تأخیر / تغییر ژورنال / ارتقا)
              │                     │
              ▼                     ▼
     سؤال از کاربر برای رمز    extract methods/validation/data/code
     (env فقط)                 از ریپوی محصول → pack stub → PR manuscripts
```

### تریگر اصلاح (نمونه)

- `action`: `update_content_from_product_repo_then_new_submission`
- `status`: `pending_register` / `fixing` / `needs_journal_change` / …
- تم‌های `remediation_themes` در reason map
- ایمیل: reject / author corrections / transfer / PDF approval

### نگاشت محصول → ریپو

`data/articles_product_repo_map.json` از `article_registry.repo_url` و پوشه‌های reject/worklist ساخته شده؛ مالک همه زیر `github.com/parsasohrab1`. اگر `product_key` خالی باشد، تا تعیین ریپوی اختصاصی از پک `articles-manuscripts` استفاده می‌شود.

## زمان‌بندی

### ۱) GitHub Actions (فعال در این PR)

فایل: `.github/workflows/daily-articles.yml`

- Cron: `0 5 * * *` (۰۵:۰۰ UTC ≈ ۰۸:۳۰ Asia/Tehran)
- `workflow_dispatch` با گزینه‌های `clear_audit_lock` و `write_pack_stubs`
- روی ریپوی **private** خروجی‌های `data/articles_daily_*.json` و صف اصلاح را commit می‌کند
- Secrets اختیاری: `GMAIL_IMAP_USER` / `GMAIL_IMAP_PASSWORD` (فقط در Secrets؛ برای dump آینده)

پس از merge این workflow خودبه‌خود روزانه اجرا می‌شود. برای تست: Actions → **daily-articles-tracker** → Run workflow.

### ۲) Cursor Automation (نیاز به ساخت توسط کاربر)

API ساخت Automation از این ایجنت در دسترس نیست (`get-automation` فقط خواندنی است). برای پوشش کامل Gmail MCP + مرورگر پورتال:

1. به [Cursor Automations](https://cursor.com/automations) بروید.
2. **New automation** بسازید، نام پیشنهادی: `Daily rejected articles tracker`.
3. Trigger: **Schedule** → هر روز (مثلاً ۰۹:۰۰ Asia/Tehran).
4. Repository: `parsasohrab1/i-petro` (و در صورت نیاز دسترسی به `articles-manuscripts`).
5. Prompt پیشنهادی (کپی کنید):

```text
Run the daily rejected/remediated article process for i-petro.

1) Read docs/articles/daily-rejected-article-process.md and ARTICLES.md.
2) Source of truth is data/articles_*.json — do not create a parallel store.
3) Use Gmail MCP on oil.ms.sohrabi@gmail.com: search recent editorialmanager/manuscriptcentral/mdpi/elsevier mail, export a JSON list to data/articles_gmail_export.json (no passwords in files).
4) Run: python -m agent articles-daily --gmail-export data/articles_gmail_export.json
   Keep audit_lock ON until the Article status audit worker's first portal pass has landed on main (or its PR merged). Then use --no-audit-lock.
5) If a portal login is blocked: ask the user for username/password in chat; put them only in env JOURNAL_PORTAL_<ID>_USER/PASSWORD for this run; never commit secrets; never submit/withdraw/approve without explicit user confirmation for that exact action.
6) For remediation jobs in data/articles_remediation_queue.json: open/update the mapped product repo toward TRL5 extracts (methods, validation, data, code) and prepare a pack branch+PR on articles-manuscripts. Do not auto-submit to journals.
7) Commit tracker JSON updates on a cursor/* branch and open/update a PR if needed. Summarize in short Persian for Parsa.
```

6. Gmail را به Cursor وصل کنید (همین حساب).
7. Enable کنید.

### ۳) جایگزین محلی ویندوز

مثل مناقصه‌ها می‌توانید Task Scheduler را روی:

```powershell
python -m agent articles-daily
```

بگذارید (`run_daily.ps1` فعلی مخصوص tender scan است؛ برای مقالات فرمان جدا بگذارید).

## هماهنگی با Article status audit

| نقش | کار |
|---|---|
| Audit worker (پاس اول) | لاگین پورتال + به‌روزرسانی `data/articles_*.json` روی شاخهٔ خودش |
| این tracker | خواندن همان فایل‌ها، Gmail، صف TRL5، درخواست credential؛ بدون لاگین موازی تا رفع `audit_lock` |

بعد از merge پاس ممیزی: یک بار workflow را با `clear_audit_lock=true` اجرا کنید یا Automation را با `--no-audit-lock` راه بیندازید.

## پیاده‌سازی در ریپو

| قطعه | مسیر |
|---|---|
| Tracker | `agent/articles_daily.py` |
| Credential gate | `agent/articles_credentials.py` |
| TRL5 / pack plan | `agent/articles_remediate.py` |
| CLI | `python -m agent articles-daily` |
| CI schedule | `.github/workflows/daily-articles.yml` |
| تست | `tests/test_articles_daily.py` |

## آنچه از کاربر لازم است

1. Merge این PR (تا workflow روزانه فعال شود).
2. ساخت Cursor Automation با prompt بالا (برای Gmail MCP + مرورگر).
3. اعلام پایان پاس ممیزی پورتال / نام شاخهٔ audit worker تا `audit_lock` برداشته شود.
4. وقتی ورود پورتال لازم شد: فقط در چت/env رمز بدهید — در فایل نه.
5. تأیید صریح برای هر submit/withdraw/approve.
6. در صورت استفاده از IMAP داخل Actions: Secrets `GMAIL_IMAP_USER` و `GMAIL_IMAP_PASSWORD`.
