# Article tracking — live coordination state

Last updated: 2026-12-12 (Asia/Tehran)

## Audit worker (status content owner)

| Field | Value |
|---|---|
| Worker | Article status audit iPetro (`bc-60c236a1-4e71-583e-8e72-e80de3a53507`) |
| Branch | `cursor/articles-status-audit-dec12-3507` |
| Repo | `parsasohrab1/i-petro` |
| Owns (do **not** rewrite from daily tracker until its PR lands) | `data/articles_email_status.json`, `data/articles_registration_status.json`, `data/articles_worklist.json`, latest mirror paragraph in `ARTICLES.md` |
| Remote | rebase tracker onto it once pushed; `audit_lock` stays **ON** until audit PR merges |
| Revival queue | audit worker will send after its commit → consume via `--revival-queue` |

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

## User-authorized ops (coordinator)

- Merge #115 when CI green + review threads resolved (authorized).
- Create Cursor Automation from docs prompt (authorized); ask coordinator if login needed.
- Credentials: report exact site + needed fields to coordinator; never write passwords to files.
- Portal submit/withdraw/approve: only after explicit user confirmation via coordinator, naming article + action.
