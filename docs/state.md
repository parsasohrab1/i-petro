# Article tracking — live coordination state

Last updated: 2026-12-13 ~09:10 Asia/Tehran (daily tracker)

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
| Google Sheet | `data/articles_google_sheet.json` — title `iPetro Articles Registry (daily)`; URL still pending (no Drive session on 13 Dec) |
| Report | `data/articles_daily_report.json` → `full_daily_summary` |
| `audit_lock` | **OFF** (still off on 13 Dec; this run did not re-lock) |
| Last run | 2026-12-13 05:39 UTC. Gmail ingest done. Portal scrape skipped (desktop browser worker could not start). |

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
| URL | _(still pending — no Google Drive session on 13 Dec; do not create a second spreadsheet)_ |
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
| blocked | 12 WRENG (ASCE password) |
| email_confirmed | **1A JGGC-01308** — Elsevier support ticket 261212-007342 (12 Dec 13:36 UTC) says the withdrawal was processed. Portal not re-opened on 13 Dec. **JPC final Submit was not clicked.** |
| pending | 11 JMGM HQCA Incomplete |
| skipped | 13 EGYR (not approved) |

## Pending user / office actions

- JGGC-D-26-01308 withdrawal is confirmed by Elsevier support email. JPC draft is still held: do not final-Submit until someone is logged into the portal and checks the manuscript is gone. This run did not click Submit.
- ASCE / JRNWRENG username+password once on desktop (item 12). Marked pending-credential. No password stored.
- Google Drive login on the agent desktop to create `iPetro Articles Registry (daily)` once — never paste the password in chat. No second spreadsheet.
- JMGM-D-26-03651 was desk-rejected on 12 Dec (novelty / premature). The transfer offer was not accepted.
- AIIM-D-26-08565 desk-rejected 13 Dec (not suitable; comments empty). ASOC-D-26-22354 rejected 12 Dec (scope / novelty). Correction tasks opened for Mohammad Parsa Sohrabi.

## 13 Dec Gmail (no portal scrape)

- Account checked: `oil.ms.sohrabi@gmail.com`.
- New rejects recorded: AIIM-D-26-08565, ASOC-D-26-22354, JMGM-D-26-03651. ADVEI-D-26-14751 rejection reason is similarity / duplicate submission.
- AIIM-D-26-08566 still with the handling editor.
- BMC Medical Informatics submission `rs-12084984` is under consideration (Research Square notice). Login link was not stored.
- Excel: `exports/articles/latest.xlsx`. Google Sheet URL still unset.

## Safety

- Never store portal/Google passwords in git
- Daily run is read-only on portals unless a mutate is pre-approved for that article
- **Never dual-submit ControlTune to JPC while JGGC-01308 is still live**

## Articles registry — 2026-12-12 15:11 Asia/Tehran

User registered 10 packs (`ثبت توسط کاربر 2026-12-12`). Marked `registered_do_not_resubmit` in JSON/Excel. Gmail MS# attached where found. Dashboard art_registry + Excel regenerated.
