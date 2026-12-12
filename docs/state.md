# Article tracking — live coordination state

Last updated: 2026-12-12 ~12:40 Asia/Tehran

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
| `audit_lock` | **ON** until user finishes per-article portal mutate approvals |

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
| Correction tasks | `data/articles_correction_tasks.json` (same original performer) |
| Builder | `agent/articles_registry_xlsx.py` via `python -m agent articles-daily` |

## Google Sheet (mirror)

| Field | Value |
|---|---|
| Title | `iPetro Articles Registry (daily)` |
| URL | _(pending — Google Drive password on agent desktop)_ |
| Spreadsheet ID | _(pending)_ |
| Sync | Overwrite in place each daily run; same sheets `خلاصه` + `رجیستری مقالات` |
| Pointer file | `data/articles_google_sheet.json` |

## Pending user actions

- Google Drive password on headed Chrome (Sheet create) — never paste in chat
- `mutate_actions_awaiting_user_confirm` in `data/articles_revive_queue.json` — explicit per-article confirm
- ASCE / JRNWRENG username+password once on desktop
- Clear `audit_lock` only after mutate approvals: `python -m agent articles-daily --no-audit-lock`

## Safety

- Never store portal/Google passwords in git
- Daily run is read-only on portals unless a mutate is pre-approved for that article
