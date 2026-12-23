# Article tracking — live coordination state

Last updated: 2026-12-23 — automation health review

> **وضعیت تازگی:** آخرین مقدار قابل مشاهده `data/articles_daily_report.json` برابر `2026-12-12T07:20+00:00` است؛ بنابراین گزارش خام مقالات در شاخه اصلی قدیمی است. گردش‌کار روزانه برای مخزن عمومی عمداً این گزارش خام را Commit نمی‌کند تا جزئیات مقاله و اطلاعات خصوصی منتشر نشود. از ۲۳ دسامبر، گردش‌کار مقالات پس از اجرای موفق، snapshot بدون اطلاعات حساس را در `data/articles_public_status.json` منتشر می‌کند؛ پایشگر روزانه نیز وضعیت تجمیعی همه تب‌ها را در `data/automation_status.json` می‌نویسد و قدیمی بودن داده‌ها را هشدار می‌دهد. اجرای واقعی Cursor/Actions و همگام‌سازی Gmail یا پورتال باید از لاگ اجرای همان ابزار تأیید شود؛ صرف وجود schedule اثبات اجرای موفق نیست.


## Merged PRs (status + Excel)

| PR | What | Status |
|---|---|---|
| [#116](https://github.com/parsasohrab1/i-petro/pull/116) | Audit revive queue + status mirrors | **merged** |
| [#115](https://github.com/parsasohrab1/i-petro/pull/115) | Daily tracker core | **merged** |
| [#119](https://github.com/parsasohrab1/i-petro/pull/119) | Persian Excel + correction tasks | **merged** |
| [#118](https://github.com/parsasohrab1/i-petro/pull/118) | Portal-verified EM reconcile + snapshot | **merged** |

## Daily tracker

| Field | Value |
|---|---|
| Spec | `docs/articles/daily-rejected-article-process.md` |
| Gmail | Full history per manuscript id; watermark after first run |
| Portal | Computer use on Automation Cloud Agent (EM magic-link); ASCE pending password |
| Excel | `exports/articles/latest.xlsx` (overwrite daily) |
| Google Sheet | `data/articles_google_sheet.json` — title `iPetro Articles Registry (daily)`; URL pending first Drive login |
| Report | `data/articles_daily_report.json` → `full_daily_summary` |
| `audit_lock` | **OFF** (cleared after mutate pass 12 Dec) |

## Cursor Automation

| Field | Value |
|---|---|
| Name | Daily rejected articles tracker |
| URL | https://cursor.com/automations/558db564-00bc-42ee-a28f-824a89920806 |
| Id | `558db564-00bc-42ee-a28f-824a89920806` |
| Schedule | **05:30 UTC** daily (= **09:00 Asia/Tehran**) |
| Repo | `parsasohrab1/i-petro` |
| Tools | Open Pull Request · Memories · Gmail MCP · computer use (default on CA) |
| Fallback | `.github/workflows/daily-articles.yml` cron `0 5 * * *` UTC |

## Excel registry

| Field | Value |
|---|---|
| Repo file | `exports/articles/latest.xlsx` |
| Rows JSON | `data/articles_registry_rows.json` |
| Correction tasks | `data/articles_correction_tasks.json` (executor = AI agent (Cursor); original performer historical) |
| Builder | `agent/articles_registry_xlsx.py` via `python -m agent articles-daily` |

## Google Sheet (mirror)

| Field | Value |
|---|---|
| Title | `iPetro Articles Registry (daily)` |
| URL | _(pending — Google Drive password on agent desktop)_ |
| Spreadsheet ID | _(pending)_ |
| Sync | Overwrite in place each daily run; same sheets `خلاصه` + `رجیستری مقالات` |
| Pointer file | `data/articles_google_sheet.json` |

## Mutate pass (12 Dec)

Board: store `internal/portal-mutate-status-dec12.md`

| Status | Items |
|---|---|
| done | 2 NED remove, 3 NED delete Incomplete, 5–6 transfer declines, 7–9 Incomplete deletes, 10 IJEPES abandon |
| done_via_email | 4 NETJOURNAL-02660 withdraw emailed (portal still Submitted) |
| held | **1C JPC Incomplete draft ready — no final Submit until JGGC-01308 withdrawn** |
| blocked | 1A JGGC-01308 withdraw (emailed only), 12 WRENG (ASCE password) |
| pending | 11 JMGM HQCA Incomplete |
| skipped | 13 EGYR (not approved) |

## Pending user / office actions

- Gmail confirm that **JGGC-D-26-01308** is withdrawn → then Submit held JPC draft (or user says submit anyway)
- ASCE / JRNWRENG username+password once on desktop (item 12)
- Google Drive password on headed Chrome (Sheet create) — never paste in chat
- JMGM HQCA Authors/Ringgold complete (item 11; Excel may take)

## Safety

- Never store portal/Google passwords in git
- Daily run is read-only on portals unless a mutate is pre-approved for that article
- **Never dual-submit ControlTune to JPC while JGGC-01308 is still live**

## Articles registry — 2026-12-12 15:11 Asia/Tehran

User registered 10 packs (`ثبت توسط کاربر 2026-12-12`). Marked `registered_do_not_resubmit` in JSON/Excel. Gmail MS# attached where found. Dashboard art_registry + Excel regenerated.
