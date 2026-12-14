# Article tracking — live coordination state

Last updated: 2026-12-14 ~09:10 Asia/Tehran (daily tracker)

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
| Portal | 14 Dec: computer use did not start (browser model usage limit). Snapshot remains 12 Dec. ASCE still pending password |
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
| done_via_email | 4 NETJOURNAL-02660 withdraw emailed; **14 Dec office sent it back** to correct the article title (not edited) |
| held | **1C JPC Incomplete draft — withdrawal of JGGC-01308 is confirmed by email; final Submit was not clicked** |
| blocked | 1A JGGC-01308 **withdrawn in the journal system** (Elsevier support 261212-007342, 12 Dec 13:36 UTC). 12 WRENG still blocked (ASCE password) |
| pending | 11 JMGM HQCA Incomplete |
| skipped | 13 EGYR (not approved) |

## Pending user / office actions

- **JGGC-D-26-01308 is withdrawn** (support ticket 261212-007342). JPC final Submit was not clicked. Say if the held JPC draft should be submitted.
- **NETJOURNAL-D-26-02660** was sent back on 14 Dec: correct the article title. The earlier request was withdrawal. Do not edit or resubmit unless you say so.
- ASCE / JRNWRENG username+password once on desktop (item 12, WRENG-8084). Never paste it in chat.
- Google Sheet `iPetro Articles Registry (daily)` is still not created (no Drive session on 14 Dec). Same file, no second copy.
- JMGM HQCA Authors/Ringgold (item 11) still pending. Approve was not clicked.
- Open transfer reminders (do not accept unless you say so): JOCSCI-D-26-03942, ASOC-D-26-22354, JMGM-D-26-03651, ENVSOFT-D-26-04512, and the NETJOURNAL-D-26-02604 reminder.

## Safety

- Never store portal/Google passwords in git
- Daily run is read-only on portals unless a mutate is pre-approved for that article
- JGGC-D-26-01308 is withdrawn per Elsevier support. JPC Submit stays unclicked until you explicitly say to submit.

## Articles registry — 2026-12-12 15:11 Asia/Tehran

User registered 10 packs (`ثبت توسط کاربر 2026-12-12`). Marked `registered_do_not_resubmit` in JSON/Excel. Gmail MS# attached where found. Dashboard art_registry + Excel regenerated.
