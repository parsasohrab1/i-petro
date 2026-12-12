# Articles under iPetro

The journal manuscript archive is a **subset of i-petro**, not a parallel status system.

| Layer | Location | Role |
|---|---|---|
| Dashboard status | i-petro → Articles (`overview` / `sent`) | Single mirror of every article: اقدام‌نشده / در دست انجام / انجام‌شده |
| Email sync | `data/articles_email_status.json` | Latest portal mail to `oil.ms.sohrabi@gmail.com` |
| Worklist | `data/articles_worklist.json` | One-by-one fix → reupload → host-journal register |
| Revive queue | `data/articles_revive_queue.json` | Reject/incomplete timelines + technical-upgrade vs change-journal paths |
| Registration | `data/articles_registration_status.json` | Confirmed manuscript IDs / portal statuses |
| Product → repo map | `data/articles_product_repo_map.json` | Rejected article product folder → `github.com/parsasohrab1/...` |
| Daily tracker | `python -m agent articles-daily` + `docs/articles/daily-rejected-article-process.md` | Gmail reconcile, credential-gated portal asks, TRL5 remediation queue (never auto-submit) |
| Excel registry | `exports/articles/latest.xlsx` · `data/articles_registry_rows.json` | All tracked articles; Persian headers; overwritten every daily run (no dated copies) |
| Manuscript files | `articles/` submodule → [articles-manuscripts](https://github.com/parsasohrab1/articles-manuscripts) | Word/PDF per product + `submission-archive/portal-ready/` |

Clone with submodules:

```bash
git clone --recurse-submodules https://github.com/parsasohrab1/i-petro.git
# or later:
git submodule update --init --recursive
```

Reject rule (dashboard): rejected → extract reason → rewrite from product manuscript → register **from scratch** at host journal. All of that is tracked only in the i-petro Articles tab.

Latest mirror (12 Dec 2026 ~13:20 Asia/Tehran, **post-mutate**): `audit_lock` **OFF**. Snapshot `data/articles_portal_snapshot.json`. Still With Editor / Submitted: CO2 `JGGC-D-26-01307`, ControlTune wrong-journal `JGGC-D-26-01308` (withdraw emailed, not confirmed), Gas `JGSE-D-26-02603`, UAVGuard `MEAS-D-26-26938`, HydroGuard `MEAS-D-26-26460`, Fuel `JFUE-D-26-16198`, LoadRecal-ENB `ENB-D-26-10856`, NET cover-letter `NETJOURNAL-D-26-02660` (withdraw emailed). **JPC** Incomplete draft UUID `e14a34f3…` ready on new submit service — **final Submit held** until 01308 withdrawn. Done this pass: NED cleanup, Incomplete deletes (JFUE/JMADE/MEAS), transfer declines, IJEPES abandon. Pending: JMGM HQCA Incomplete; WRENG ASCE password. Board: store `portal-mutate-status-dec12.md`; mutate list in `data/articles_revive_queue.json`.

### Rejected → re-register package
- Audit: `data/articles_reject_audit.json` (collection check: all rejected MSS found)
- Package: `articles/submission-archive/rereg-from-scratch/` (19 folders; each has `REWRITE-*.docx` from product repo + prior portal file)
- Worklist: `data/articles_worklist.json` (`mode: reregister_all_rejects_from_scratch`)
