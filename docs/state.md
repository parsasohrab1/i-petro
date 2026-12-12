# Article tracking — live coordination state

Last updated: 2026-12-12 ~11:00 Asia/Tehran

## Audit worker (status content owner)

| Field | Value |
|---|---|
| Worker | Article status audit iPetro (`bc-60c236a1-4e71-583e-8e72-e80de3a53507`) |
| Branch | `cursor/articles-status-audit-dec12-3507` |
| Repo | `parsasohrab1/i-petro` |
| Owns (do **not** rewrite from daily tracker until its PR lands) | `data/articles_email_status.json`, `data/articles_registration_status.json`, `data/articles_worklist.json`, latest mirror paragraph in `ARTICLES.md` |
| PR | https://github.com/parsasohrab1/i-petro/pull/116 |
| Revival queue | `data/articles_revive_queue.json` (consume only; do not rewrite status fields) |
| Rebase | rebase `cursor/daily-article-tracking-3b21` onto audit branch **after #116 merges** |
| `audit_lock` | stays **ON** until #116 merges |

## Daily tracker (this work)

| Field | Value |
|---|---|
| Branch | `cursor/daily-article-tracking-3b21` |
| PR | https://github.com/parsasohrab1/i-petro/pull/115 |
| Spec | `docs/articles/daily-rejected-article-process.md` |
| Gmail policy | **Full history per manuscript id** — no fixed calendar window; daily run appends only new message ids |
| Writable now (code path) | tracker overlays / reports / remediation queue / `docs/state.md` — **not** audit-owned status files |
| `audit_lock` | **ON** until audit PR lands; clear only then (`--no-audit-lock`) |

## Revival paths (queue labels)

| kind | label_fa |
|---|---|
| `scientific_upgrade_trl5` | افزایش دانش فنی تا TRL5 و ثبت جدید |
| `journal_change` | تغییر ژورنال (ژورنال پیشنهادی + دلیل) |

Focus IDs from audit revive_queue: controltune, gridguard, ipind, npp-hmi, damops, leakgraph-envsoft, omicsguard, barekat-crmethods, hqca-jmgm, loadrecal-ijepes, fuel-incomplete-duplicate, jimh-batch.

## Credential blocker (from audit — ask user; never store in files)

- Account hint: `oil.ms.sohrabi@gmail.com`
- Need: Elsevier Editorial Manager username + password (or live SSO)
- Sites: editorialmanager.com journals listed in `articles_revive_queue.json` → `portal_login_blocker.sites`
- Mutating portal actions listed under `mutate_actions_awaiting_user_confirm` require explicit per-article user confirm

## User-authorized ops (coordinator)

- Merge #115 when CI green + review threads resolved (authorized).
- Create Cursor Automation from docs prompt (authorized); ask coordinator if login needed.
- Credentials: report exact site + needed fields to coordinator; never write passwords to files.
- Portal submit/withdraw/approve: only after explicit user confirmation via coordinator, naming article + action.

## Cursor Automation status (2026-12-12 ~11:00 Asia/Tehran)

- Attempt by [Create Cursor daily Automation](bc-44828b55-d4ca-526f-a9b5-7f5c6fe9b7f3): **not created**.
- Blocker: browser hit Cursor WorkOS login (`authenticator.cursor.sh`) + Cloudflare human check; no signed-in session on this desktop.
- Need from user (via coordinator): signed-in Cursor session for the account that can manage Automations on `parsasohrab1/i-petro` — or one-time credentials / desktop sign-in for this run only (never store in repo).
- Screenshots: `/opt/cursor/artifacts/automations-login-wall.png`, `/opt/cursor/artifacts/automations-headed.png`
- Fallback already in PR: GitHub Actions `daily-articles-tracker` cron (`0 5 * * *` UTC).
