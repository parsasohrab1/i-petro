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

Latest mirror (12 Dec 2026 Asia/Tehran, **post-correction sync**): AI-agent corrections for the 62 open items executed; packs on `articles-manuscripts` main (PRs #3–#6 merged). **Correction executor / owner = `AI agent (Cursor)`** — no corrective task is assigned to any person; `نام انجام‌دهنده` remains historical only. Outcomes in `data/articles_correction_tasks.json` + Excel `نتیجه اصلاح`: ready to register · already registered / do not resubmit · blocked on portal action · needs honest data. Excel: `exports/articles/latest.xlsx` (overwrite only).

Still With Editor / Submitted (do not resubmit): CO2 `JGGC-D-26-01307`, Gas `JGSE-D-26-02603`, UAVGuard `MEAS-D-26-26938`, HydroGuard `MEAS-D-26-26460`, Fuel `JFUE-D-26-16198`, LoadRecal-ENB `ENB-D-26-10856`, HydroGate `HYDROL90703`, plus Energy Reports inventory/EOR/CityEnergy actives. **ControlTune:** `JGGC-D-26-01308` still needs Withdraw (emailed; not confirmed); JPC Incomplete draft exists — **do not final Submit** until 01308 withdrawn (agent does not touch JPC draft). Remaining user portal actions: JMGM HQCA Edit→Build→Approve; WRENG-8084 Sent Back (ASCE login); confirm NETJOURNAL-D-26-02660 withdraw office action; register ready packs when chosen. Mutate board: `data/articles_revive_queue.json`.

### Rejected → re-register package
- Audit: `data/articles_reject_audit.json` (collection check: all rejected MSS found)
- Package: packs under `articles-manuscripts` `*-upload/برای-ثبت/` (Dec-12 AI rebuild) + legacy `articles/submission-archive/rereg-from-scratch/`
- Worklist: `data/articles_worklist.json` (correction executor = AI agent; outcomes synced from slices A–D)
