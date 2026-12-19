# Article tracking — live coordination state

Last updated: 2026-12-19 ~09:10 Asia/Tehran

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
| Google Sheet | `data/articles_google_sheet.json` — title `iPetro Articles Registry (daily)`; URL `https://docs.google.com/spreadsheets/d/1zHST0gALGMD8_cvnoCGHRGhCAn6j_feE/edit` (overwrite in place; 19 Dec sync blocked) |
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
| URL | https://docs.google.com/spreadsheets/d/1zHST0gALGMD8_cvnoCGHRGhCAn6j_feE/edit?gid=917629631#gid=917629631 |
| Spreadsheet ID | `1zHST0gALGMD8_cvnoCGHRGhCAn6j_feE` |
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

## Daily run 2026-12-19

- Gmail: 61 verified messages ingested; no journal mail on 19 Dec before 05:31 UTC. Watermarks written.
- New 18 Dec rejects: GEOEN47914–47922; IJMEDI-D-26-07707 desk reject; JGSE-D-26-02603 novelty reject confirmed.
- 18 Dec transfers confirmed and left Sent Back / not submitted: NED, RINENG, EAAI, IBMED, CMPB Update, MEEGID, PMEDR, JLP, Computer Networks, ACAGS. **Not approved.**
- Portal scrape: computer use did not start (model usage limit). Snapshot remains 12 Dec.
- Excel overwritten: `exports/articles/latest.xlsx` (174 rows).
- Google Sheet not overwritten this run. Same spreadsheet ID; no second copy.
- Correction tasks: open 74, closed 37; created `art_corr_GEOEN47915`; closed 8 transferred rows; reopened JGSE and GEOEN47914.

## Pending user / office actions

- Do not complete/approve 18 Dec destination transfers without explicit confirmation
- ASCE / JRNWRENG username+password once on desktop (WRENG-8084 / 8096 / 8097, HEENG-7366)
- Google Drive / desktop browser so the existing Sheet can be overwritten in place — never paste passwords in chat
- JMGM HQCA Authors/Ringgold complete (item 11)
- JGGC-D-26-01308: no mail after 12 Dec support reply; do not Submit ControlTune again (`JPROCONT-D-26-01403` already exists)

## Safety

- Never store portal/Google passwords in git
- Daily run is read-only on portals unless a mutate is pre-approved for that article
- **Never dual-submit ControlTune to JPC while JGGC-01308 is still live**

## Articles registry — 2026-12-12 15:11 Asia/Tehran

User registered 10 packs (`ثبت توسط کاربر 2026-12-12`). Marked `registered_do_not_resubmit` in JSON/Excel. Gmail MS# attached where found. Dashboard art_registry + Excel regenerated.
