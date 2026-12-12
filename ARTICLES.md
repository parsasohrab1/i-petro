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

Latest mirror (12 Dec 2026, Asia/Tehran): Gmail full-history audit in `data/articles_email_status.json`; revive paths in `data/articles_revive_queue.json`. OK / do not resubmit: CO2 `JGGC-D-26-01307`, Gas `JGSE-D-26-02603` (with editor), UAVGuard `MEAS-D-26-26938`, HydroGuard `MEAS-D-26-26460`, HVAC `ENB-D-26-10852`, LoadRecal-ENB `ENB-D-26-10856`, Fuel propane `JFUE-D-26-16198` (Incomplete duplicate still open), EAAI XAI `EAAI-26-40341`, EGYR `05440/05441/05442`, CAGEO `CAGEO-D-26-02428`, ASOC AquiferGuard `ASOC-D-26-22354`, HydroGate JoH `HYDROL90703`. Urgent cleanup (user confirm before mutate): ControlTune wrong `JGGC-D-26-01308` → Withdraw then JPC; NPP NED Waiting Approval → Unsubmit (do not Approve); NPP `NETJOURNAL-D-26-02660` cover-letter submit → Withdraw; Decline APEN gas transfer. Fresh rejects needing revive: IPIND `JMADE-D-26-08860`, NPP `NETJOURNAL-D-26-02604`, GridGuard `EPSR-D-26-12747`, DamOps `HYDROL90741`, ENVSOFT `ENVSOFT-D-26-04512`, OmicsGuard `pr-2026-011017`, barekat `CR-METHODS-D-26-00833`. Sent Back: IJEPES LoadRecal, JMGM HQCA, WRENG-8084. EM portals not re-read inside login (Elsevier credentials needed). Manuscript archive: [articles-manuscripts](https://github.com/parsasohrab1/articles-manuscripts) / [articles-products-dev](https://github.com/parsasohrab1/articles-products-dev).

### Rejected → re-register package
- Audit: `data/articles_reject_audit.json` (collection check: all rejected MSS found)
- Package: `articles/submission-archive/rereg-from-scratch/` (19 folders; each has `REWRITE-*.docx` from product repo + prior portal file)
- Worklist: `data/articles_worklist.json` (`mode: reregister_all_rejects_from_scratch`)
