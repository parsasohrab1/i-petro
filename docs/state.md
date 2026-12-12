# Article tracking — live coordination state

Last updated: 2026-12-12 ~11:05 Asia/Tehran

## Audit worker (status content — merged)

| Field | Value |
|---|---|
| Worker | Article status audit iPetro (`bc-60c236a1-4e71-583e-8e72-e80de3a53507`) |
| PR | https://github.com/parsasohrab1/i-petro/pull/116 — **merged** (`4a170b0` on `main`) |
| Status files now on main | `data/articles_email_status.json`, `data/articles_registration_status.json`, `data/articles_worklist.json`, `data/articles_revive_queue.json`, latest mirror in `ARTICLES.md` |
| Tracker rule | Consume revive_queue; **do not rewrite** those status fields while `audit_lock` is ON |

## Daily tracker (this work)

| Field | Value |
|---|---|
| Branch | `cursor/daily-article-tracking-3b21` (rebased onto `main` @ `4a170b0`) |
| PR | https://github.com/parsasohrab1/i-petro/pull/115 |
| Spec | `docs/articles/daily-rejected-article-process.md` |
| Gmail policy | **Full history per manuscript id** — no fixed calendar window; daily run appends only new message ids |
| Writable | overlays / reports / remediation queue / `docs/state.md` — not status JSON while locked |
| `audit_lock` | **ON** until user finishes Elsevier portal login + per-article mutate approvals; then clear with `--no-audit-lock` |

## Revival paths (queue labels)

| kind | label_fa |
|---|---|
| `scientific_upgrade_trl5` | افزایش دانش فنی تا TRL5 و ثبت جدید |
| `journal_change` | تغییر ژورنال (ژورنال پیشنهادی + دلیل) |

Focus IDs from audit revive_queue: controltune, gridguard, ipind, npp-hmi, damops, leakgraph-envsoft, omicsguard, barekat-crmethods, hqca-jmgm, loadrecal-ijepes, fuel-incomplete-duplicate, jimh-batch.

## Portal read-only pass (2026-12-12 ~11:55 Asia/Tehran)

- Elsevier SSO via one-time email link succeeded; most EM journals read.
- Snapshot: `data/articles_portal_snapshot.json`.
- Key correction: `ENB-D-26-10852` HVAC is **Completed-Reject** on portal.
- Still blocked: JRNWRENG ASCE username/password.
- Mutate actions still await explicit user confirm (12-item list in revive_queue).

## Credential blocker (ask user; never store in files)

- Account hint: `oil.ms.sohrabi@gmail.com`
- Elsevier EM SSO: **resolved** 12 Dec via one-time link (most journals readable)
- Remaining need: ASCE `jrnwreng` username + password — see `portal_login_blocker.need` / `.sites` / `.still_blocked`
- Mutating portal actions under `mutate_actions_awaiting_user_confirm` require explicit per-article user confirm

## User-authorized ops (coordinator)

- Merge #115 when CI green + review threads resolved (authorized).
- Create Cursor Automation from docs prompt (authorized); ask coordinator if login needed.
- Credentials: report exact site + needed fields to coordinator; never write passwords to files.
- Portal submit/withdraw/approve: only after explicit user confirmation via coordinator, naming article + action.

## Cursor Automation status (2026-12-12 ~11:00 Asia/Tehran)

- Attempt by [Create Cursor daily Automation](bc-44828b55-d4ca-526f-a9b5-7f5c6fe9b7f3): **not created**.
- Blocker: browser hit Cursor WorkOS login (`authenticator.cursor.sh`) + Cloudflare human check; no signed-in session on this desktop.
- Need from user (via coordinator): signed-in Cursor session for Automations on `parsasohrab1/i-petro`.
- Fallback: GitHub Actions `daily-articles-tracker` cron (`0 5 * * *` UTC).
