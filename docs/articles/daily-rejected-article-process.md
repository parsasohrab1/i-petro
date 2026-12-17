# فرآیند روزانه پیگیری مقالات رد/اصلاح‌شده

این سند مشخصات عملیاتی + پیاده‌سازی داخل `i-petro` است. مخاطب: پارسا و ایجنت‌های Cursor.

وضعیت زندهٔ هماهنگی: [`docs/state.md`](../state.md).  
متن کامل پرامپت Automation: [`docs/articles/daily-automation-prompt.md`](daily-automation-prompt.md).  
دروازهٔ پیش از ثبت: [`docs/articles/pre-submit-gate.md`](pre-submit-gate.md) و [`pre-submit-gate.json`](pre-submit-gate.json).

## هدف

هر روز، بدون درخواست دستی کاربر و **بدون منتظر ماندن برای پاسخ کاربر**، **نسخه کامل**:

1. وضعیت مقالات را از **Gmail** (`oil.ms.sohrabi@gmail.com`) و **پورتال ژورنال** (ورود واقعی با computer use) بازبینی کند.
2. لایه‌های وضعیت iPetro را به‌روز کند (منبع حقیقت واحد) — با رعایت `audit_lock` تا وقتی mutateهای پورتال تأیید نشده‌اند.
3. برای هر مقالهٔ رد / major revision / technical concern: **بدون بلاک روی کاربر** محصول را تا **maturity level 5** با دادهٔ عمومی واقعی ارتقا دهد، PR محصول بزند، نسخهٔ مقاله را بازنویسی کند، ژورنال no-APC مناسب‌تر (که قبلاً رد نکرده) انتخاب کند، بستهٔ journal-ready زیر `docs/articles/` و Library بسازد، **دروازهٔ پیش از ثبت را PASS کند**، و ثبت را فقط تا جایی پیش ببرد که رمز / 2FA / ORCID OAuth / پرداخت لازم نباشد.
4. برای هر مقالهٔ رد/نیازمند اصلاح: مسیر احیا (`scientific_upgrade_trl5` یا `journal_change` در صف داخلی) و **تسک اصلاح**؛ اجرای remediation با **یک worker/subtask به ازای هر مقاله، موازی**.
5. اکسل `exports/articles/latest.xlsx` و **همان محتوا در Google Sheet** (بازنویسی درجا، بدون نسخهٔ جدید) را به‌روز کند.
6. **گزارش کوتاه صبحگاهی** بنویسد (چه عوض شد، چه در صف است، اقدامات فقط-کاربر) در خلاصهٔ run و PR؛ گزارش کامل روزانه در `data/articles_daily_report.json` (`full_daily_summary`) هم حفظ شود.
7. اگر ورود مسدود بود: اقدام را در `user-only` گزارش کند (رمز فقط روی دسکتاپ ایجنت؛ هرگز در چت/فایل/ریپو). **هرگز** بدون تأیید صریح mutate پورتال نکند.
8. برای هر نامهٔ رد جدید: اگر حالت شکست در دروازه نیست، همان روز یک قاعده از متن تصمیم اضافه کند (`pre-submit-gate append`). سیاست ژورنال را از خودِ نامه نقل کند و سیاست نسازد. ردِ scope یا suitability که یک ردهٔ مقاله را مشخص می‌کند قاعدهٔ block جدا است، نه فقط یک منبع روی PSG-001. چک باید آن ژورنال را برای همان رده رد کند مگر `Quote:` دامنه همان رده را پوشش دهد. اگر چک هنوز در کد نیست، همان تغییر کد و تست را هم بیاورد. PSG-015 (Safety Science: aviation delay-ops و ادعای مدل زبانی روی NTSB) و PSG-016 (JOIM: مقالات غیر integrative medicine) همین الگو هستند و دوباره اضافه نمی‌شوند.

### استثنا

- **NETJOURNAL-D-26-02676** را برای remediation محصول / بازنویسی / ثبت مجدد اجرا نکن (کارگر دیگر در حال انجام است). به‌روزرسانی وضعیت از Gmail در صورت وجود مجاز است.

### نویسنده

در همهٔ فیلدهای نویسنده / کاور / فرم: **محمد پارسا سهرابی (Mohammad Parsa Sohrabi)**.  
در ادعاهای محصول و بسته از عبارت **«maturity level N»** استفاده کن. برچسب بلوغِ ممنوع را ننویس.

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
| گزارش روزانه | `data/articles_daily_report.json` (+ `full_daily_summary` + morning report) |
| پرامپت Automation | `docs/articles/daily-automation-prompt.md` |
| دروازهٔ پیش از ثبت | `docs/articles/pre-submit-gate.md` + `pre-submit-gate.json` |
| نتیجهٔ دروازه در هر بسته | `CHECKLIST.md` + `PRE-SUBMIT-GATE.json` با وضعیت PASS |
| هماهنگی زنده | `docs/state.md` |

## Gmail

- برای هر REG: `subject:"<REG>" OR "<REG>"` — **بدون** `newer_than` / `after:`.
- اجرای روزانه فقط message idهای جدید را اضافه می‌کند (watermark per-reg؛ id مصنوعی برای پیام‌های بدون id).
- Outcomes مورد توجه: decision, rejection, revise, withdrawn, desk reject, technical concern / major revision.

## پورتال (computer use)

- Cursor Automation هر روز یک **Cloud Agent با desktop/browser پیش‌فرض** می‌سازد (نیازی به ابزار Browser در Tools picker نیست).
- Elsevier EM: magic-link / OTP از Gmail — فقط read-only مگر mutate از پیش تأیید شده در `mutate_actions_awaiting_user_confirm`.
- ASCE / JRNWRENG: رمز یک‌بار روی دسکتاپ؛ هرگز در git.
- ثبت مجدد / registration: فقط بعد از PASS دروازه، و فقط اگر بدون password / 2FA / ORCID OAuth / payment ممکن باشد؛ وگرنه stop + لیست در morning report. بسته تا وقتی `CHECKLIST.md` و `PRE-SUBMIT-GATE.json` هر دو PASS نیستند READY-TO-SUBMIT نیست.
- Fallback بدون browser: GitHub Actions + snapshot/overlay موجود.

## فرمان اجرا

```bash
python -m agent articles-daily
python -m agent articles-daily --gmail-export path/to/dump.json
python -m agent articles-daily --revival-queue data/articles_revive_queue.json
python -m agent articles-daily --no-audit-lock   # فقط بعد از تأیید mutateها
python -m agent articles-daily --write-pack-stubs
python -m agent pre-submit-gate lint
python -m agent pre-submit-gate check --pack path/to/pack
python -m agent pre-submit-gate append --rule path/to/new-rule.json
```

## قوانین سخت ایمنی

- رمز پورتال/جیمیل/گوگل در `data/` یا git ممنوع است.
- `submit` / `withdraw` / `approve` / `decline` / `delete` بدون تأیید صریح کاربر ممنوع است.
- بستهٔ ارسال مجدد: branch+PR روی محصول و/یا `articles-manuscripts`؛ ثبت پورتال فقط بعد از PASS دروازه و فقط در محدودهٔ بدون credential/payment.
- اجرای صبحگاهی را برای تأیید کاربر متوقف نکن.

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
        ├─ correction tasks
        ├─ overwrite Google Sheet in place
        ├─ for each reject / major-revision / technical-concern
        │     (skip NETJOURNAL-D-26-02676 product work):
        │     parallel worker → product maturity level 5 + PR
        │     → rewrite MS → no-APC journal → docs/articles pack
        │     → pre-submit-gate check (PASS in CHECKLIST + PRE-SUBMIT-GATE.json)
        │     → on a new failure mode, append a gate rule from the decision text
        │     → register only if gate PASS and no password/2FA/ORCID/payment
        └─ Open/update PR + short morning report
              (changed / queued / user-only)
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

Prompt (خلاصه — متن کامل در [`daily-automation-prompt.md`](daily-automation-prompt.md) و UI Automation):

```text
You are the daily rejected-articles tracker and remediation orchestrator for parsasohrab1/i-petro.

1) Gmail MCP (oil.ms.sohrabi@gmail.com): full-history per REG; capture decision/reject/revise/withdrawn/desk-reject/technical-concern; watermarks after first run.
2) Computer use: Elsevier EM magic-link via Gmail (read-only). ASCE password = user-only. No portal mutate unless pre-approved.
3) Run python -m agent articles-daily; overwrite Excel + Google Sheet; write full_daily_summary; open/update tracker PR; respect audit_lock.
4) For EVERY rejection or major-revision/technical-concern (EXCEPT NETJOURNAL-D-26-02676): one parallel worker per paper — find parsasohrab1 product repo, fix gaps (reviewer comments or typical: real public data, baselines, ablations, stats, reproducibility, scope), raise to maturity level 5, open product PR, rewrite manuscript, pick better no-APC journal not previously rejected, build docs/articles + Library pack, run python -m agent pre-submit-gate check and do not register unless it exits 0 (PASS in CHECKLIST.md and PRE-SUBMIT-GATE.json). If the decision states a new failure mode, append a gate rule from that text. A scope or suitability letter that rejects a paper class becomes its own block rule that refuses that journal for the class unless the aims Quote covers it; do not only add a source on PSG-001. PSG-015 through PSG-022 already cover the 15–17 Dec 2026 Safety Science, JOIM, CEJ methanol, JCLEPRO duplicate, IJMEDI sibling/imaging/guide, Polymer Testing transfer, and ECN protocol letters. Start registration only if the gate passed and no password/2FA/ORCID OAuth/payment is required; otherwise stop and list user-only. Author: محمد پارسا سهرابی (Mohammad Parsa Sohrabi). Say maturity level N. Never wait for the user.
5) End with a short morning report: what changed, what is queued, user-only actions.

Fallback: GH Actions daily-articles.yml. Never persist credentials.
```

### ۲) GitHub Actions (fallback)

`.github/workflows/daily-articles.yml` — cron `0 5 * * *` UTC. بدون browser زنده؛ commit خروجی‌های tracker (بدون remediation محصول موازی).

## پیاده‌سازی

| قطعه | مسیر |
|---|---|
| Tracker | `agent/articles_daily.py` |
| Credential gate | `agent/articles_credentials.py` |
| Revival / maturity-5 queue | `agent/articles_remediate.py` |
| Excel registry | `agent/articles_registry_xlsx.py` |
| Correction tasks | `agent/articles_correction_tasks.py` |
| Google Sheet pointer | `data/articles_google_sheet.json` |
| Automation prompt (canonical) | `docs/articles/daily-automation-prompt.md` |
| Pre-submit gate | `docs/articles/pre-submit-gate.md`, `agent/pre_submit_gate.py` |
| CLI | `python -m agent articles-daily`; `python -m agent pre-submit-gate` |
| CI schedule | `.github/workflows/daily-articles.yml` |
| Cursor Automation | `558db564-00bc-42ee-a28f-824a89920806` |
| تست | `tests/test_articles_daily.py`, `tests/test_articles_registry_xlsx.py`, `tests/test_articles_correction_tasks.py`, `tests/test_pre_submit_gate.py` |
