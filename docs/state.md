# Article tracking — live coordination state

Last updated: 2026-12-15 ~09:10 Asia/Tehran (daily tracker)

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
| Google Sheet | `data/articles_google_sheet.json` — title `iPetro Articles Registry (daily)`; URL still pending (no Drive session on 15 Dec; do not create a second copy) |
| Report | `data/articles_daily_report.json` → `full_daily_summary` |
| `audit_lock` | **OFF** (cleared after mutate pass 12 Dec) |
| 15 Dec run | Gmail +42 messages. Excel `exports/articles/latest.xlsx` regenerated. Portal scrape did not start (computer-use quota); snapshot stays 12 Dec. No portal mutate clicked. |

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
| URL | _(pending — no Drive session on 15 Dec; do not create a second spreadsheet)_ |
| Spreadsheet ID | _(pending)_ |
| Sync | Overwrite in place each daily run; same sheets `خلاصه` + `رجیستری مقالات` |
| Pointer file | `data/articles_google_sheet.json` |

## Mutate pass (12 Dec)

Board: store `internal/portal-mutate-status-dec12.md`

| Status | Items |
|---|---|
| done | 2 NED remove, 3 NED delete Incomplete, 5–6 transfer declines, 7–9 Incomplete deletes, 10 IJEPES abandon |
| done_via_email | 4 NETJOURNAL-02660 withdraw emailed (portal still Submitted) |
| receipt in | **1C** JPROCONT-D-26-01403 confirming mail 14 Dec (handling editor). Do not submit ControlTune again. |
| blocked | 1A JGGC-01308 withdraw (emailed only), 12 WRENG (ASCE password) |
| pending | 11 JMGM HQCA Incomplete |
| skipped | 13 EGYR (not approved) |

## Pending user / office actions

- **JPROCONT-D-26-01403** receipt is in (14 Dec, handling editor). Do not submit ControlTune again. No Gmail newer than the 12 Dec support reply on **JGGC-D-26-01308** (ticket 261212-007342).
- ASCE / JRNWRENG username+password once on desktop (WRENG-8084). WRENG-8096 and WRENG-8097 are separate new receipts.
- Google Drive sign-in on the agent desktop to create `iPetro Articles Registry (daily)` once — never paste the password in chat
- BAE-D-26-11187 transfer offer to Energy & Buildings is open; do not click Agree or Decline without approval
- Fuel EOR PDF built 14 Dec, no manuscript number yet; do not approve from the tracker
- BMC amendments (HSR `e784eac6…`, MIDM `6bbdd1e0…`) requested 14 Dec, about two days; BIB-26-3308 unsubmitted for a main file
- JMGM HQCA Authors/Ringgold complete (item 11; Excel may take)

## Safety

- Never store portal/Google passwords in git
- Daily run is read-only on portals unless a mutate is pre-approved for that article
- **Never dual-submit ControlTune to JPC while JGGC-01308 is still live**

## Articles registry — 2026-12-12 15:11 Asia/Tehran

User registered 10 packs (`ثبت توسط کاربر 2026-12-12`). Marked `registered_do_not_resubmit` in JSON/Excel. Gmail MS# attached where found. Dashboard art_registry + Excel regenerated.
