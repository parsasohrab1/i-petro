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

Latest mirror (2026-12-12 15:11 Asia/Tehran, **user-registered 10 packs**): Parsa registered ward-census, tumour, persian-discharge, barekat-genomics, gridguard, claimsguard, smart-triage, hai-sentinel, ilift, mrna. Status → `registered_do_not_resubmit`; note `ثبت توسط کاربر 2026-12-12`. Gmail IDs where confirmed: ward-census (no Gmail MS#), tumour `BIB-26-3308`, persian-discharge `CMPB-D-26-10836`, barekat-genomics (no Gmail MS#), gridguard (no Gmail MS#), claimsguard `JBI-26-4826`, smart-triage `IJMEDI-D-26-07707`, hai-sentinel (no Gmail MS#), ilift `GEOEN47914`, mrna `COREL-D-26-07813`. Actual hosts sometimes differ from pack targets (persian→CMPB, claims→JBI, smart-triage→IJMI, hai→IJID). **Correction executor / owner = `AI agent (Cursor)`**. Excel: `exports/articles/latest.xlsx` (overwrite only). Next-20 list in coordinator store `docs/next-20-packs-dec12.md`.



Still With Editor / Submitted (do not resubmit): CO2 `JGGC-D-26-01307`, Gas `JGSE-D-26-02603`, UAVGuard `MEAS-D-26-26938`, HydroGuard `MEAS-D-26-26460`, Fuel `JFUE-D-26-16198`, LoadRecal-ENB `ENB-D-26-10856`, HydroGate `HYDROL90703`, plus Energy Reports inventory/EOR/CityEnergy actives. **ControlTune:** `JGGC-D-26-01308` still needs Withdraw (emailed; not confirmed); JPC Incomplete draft exists — **do not final Submit** until 01308 withdrawn (agent does not touch JPC draft). Remaining user portal actions: JMGM HQCA Edit→Build→Approve; WRENG-8084 Sent Back (ASCE login); confirm NETJOURNAL-D-26-02660 withdraw office action; register ready packs when chosen.  Newly user-registered (do not resubmit): BIB-26-3308, CMPB-D-26-10836, JBI-26-4826, IJMEDI-D-26-07707, GEOEN47914, COREL-D-26-07813; plus ward-census / barekat-genomics / gridguard / hai-sentinel (MS# pending or absent in Gmail). Mutate board: `data/articles_revive_queue.json`.

### Rejected → re-register package
- Audit: `data/articles_reject_audit.json` (collection check: all rejected MSS found)
- Package: packs under `articles-manuscripts` `*-upload/برای-ثبت/` (Dec-12 AI rebuild) + legacy `articles/submission-archive/rereg-from-scratch/`
- Worklist: `data/articles_worklist.json` (correction executor = AI agent; outcomes synced from slices A–D)

### Remaining packs shard C (12 Dec 2026 Asia/Tehran)
- Executor: `AI agent (Cursor)`.
- Six packs marked `pack_ready` with chosen journals (JCP / CCST mutex / BMC MIDM / SLAS Technology / NED / EAAI).
- Manuscripts PR branch: `cursor/remaining-packs-shard-c-84e6`.
- Updated: 2026-12-12 15:26 Asia/Tehran.

### Remaining packs shard A (12 Dec 2026)
- Updated `2026-12-12 15:31 Asia/Tehran` by AI agent: six packs marked `pack_ready` (adwr-jhe, avguard, eign-methanol, inescape, lnp-stereo, spe-routing).
- Packs live in articles-manuscripts `*-upload/برای-ثبت` (branch `cursor/remaining-packs-shard-a-046a` / PR #9).
- Actions: `{"adwr-jhe": "updated:2", "avguard": "updated:1", "eign-methanol": "updated:1", "inescape": "updated:1", "lnp-stereo": "updated:1", "spe-routing": "updated:1"}`.
- Rebased onto main after shard C merge; both shards kept.

### Remaining packs shard B (12 Dec 2026 Asia/Tehran)
AI agent rebuilt journal-ready packs for: `adwr-streamflow` → Journal of Hydrologic Engineering (ASCE); `cart` → Cytotherapy; `global-eor` → Journal of Petroleum Exploration and Production Technology; `intellisys-uav` → Journal of Intelligent & Robotic Systems; `neuropredict` → Journal of Medical Systems; `stratguard-reliability` → Petroleum Geoscience. Status `pack_ready`. Packs in articles-manuscripts `*-upload/برای-ثبت` (PR #10 merged). No portal Submit/Withdraw.

### Registered-articles list (12 Dec 2026 Asia/Tehran)
- Gmail reconcile (`oil.ms.sohrabi@gmail.com`) → `exports/articles/registered-articles-list.xlsx` (full history: received / with-editor / rejected / withdraw).
- Store copies: `docs/registered-articles-list-dec12.xlsx` + `.csv`.
- Registry statuses flipped where Gmail showed rejected but Excel still said awaiting review; new Dec-12 confirmations appended to `articles_registration_status.json`.
- Updated: 2026-12-12 17:54 Asia/Tehran.

### Retargeted Q1 fee-free energy packs (13 Dec 2026)
- Updated `2026-12-12 23:52 Asia/Tehran` by AI agent: seven packs retargeted to Scimago-Q1 SUB-0 journals (adwr-jhe→JoH, adwr-streamflow→ASCE JWRPM, eign-methanol→CEJ, spe-routing→Geoenergy, global-eor→Fuel, stratguard-reliability→Geoenergy, ccus→JCP).
- Canonical packs: articles-manuscripts `retargeted-q1/<slug>/برای-ثبت` (branch `cursor/retarget-q1-energy-3eb2`). Older `*-upload` / journal-change folders marked SUPERSEDED.
- MUTEX: adwr-jhe XOR adwr-streamflow; ccus XOR applied-energy-petro; no dual HydroGate HYDROL90703; no dual EGYR EORScreen.
- Actions: `{"adwr-jhe": "appended", "adwr-streamflow": "updated:1", "eign-methanol": "updated:1", "spe-routing": "updated:1", "global-eor": "updated:2", "stratguard-reliability": "updated:1", "ccus": "updated:1"}`.

### Retargeted Q1 fee-free Batch B (13 Dec 2026 Asia/Tehran)
- Executor: `AI agent (Cursor)`.
- Seven packs: healthinfo→IJMI; ioch→CMPB; aquiferguard-jstars→EMS; telecare-bmcmi→JMS; omicsguard-bib→CBM; hqca-jmgm→JCIM (pending JMGM Sent Back decision); leakgraph-hydro→ASCE JWRPM (note WRENG-8084; one path).
- Packs in `articles-manuscripts/retargeted-q1/<slug>/برای-ثبت`.
- Updated: 2026-12-12 23:57 Asia/Tehran.

### User-registered corrected 14 (14 Dec 2026 Asia/Tehran)
- User (Parsa Sohrabi) registered all 14 corrected/journal-changed packs in journal portals.
- Registry status → `ثبت شده و در انتظار داوری`; date `2026-12-14`; MS# pending portal assignment.
- Slugs: adwr-jhe, adwr-streamflow, healthinfo, ioch, aquiferguard-jstars, telecare-bmcmi, omicsguard-bib, hqca-jmgm, leakgraph-hydro, global-eor, controltune-jpc, damops-jwrpm, ipind-ijp, npp-hmi-annals.
- Stale journals fixed to current Q1 hosts for aquiferguard (EMS), omicsguard (CBM), healthinfo (IJMI), ioch (CMPB), controltune (JPC), hqca (JCIM).
- Excel: `exports/articles/latest.xlsx` overwritten in place. Script: `scripts/sync_registered_corrected14_dec14.py`.
- Ready-to-submit Library count drops to **22** (NEW only). No portal clicks by agent.

### Queue cleanup + Gmail audit (15 Dec 2026 Asia/Tehran)
- Author: **محمد پارسا سهرابی** / Mohammad Parsa Sohrabi.
- JOB1: All prepared packs (NEW-22, RAR-15 remnants, Q1-retargeted, journal-changed, 7 Persian papers) removed from ready-to-submit / awaiting-registration queue → `in registration (user, 2026-12-15)` (Library queue **0**; pack content kept).
- JOB2: Gmail MCP audit (`oil.ms.sohrabi@gmail.com`) applied real statuses/MS#s; new rejects needing journal change flagged (OmicsGuard simultaneous-submission, Measurement UAVGuard, JOIM×2, NET spe-routing wrong host, CAGEO code desk-reject, BAE transfer).
- Script: `scripts/sync_queue_cleanup_gmail_audit_dec15.py`. Report (Library): `docs/gmail-status-report-dec15.md`.
- No portal Submit/Withdraw/Delete; no outbound email.

### Persian medical second papers → in registration (15 Dec 2026 Asia/Tehran)
- User registered three Persian medical **second** papers on 2026-12-15: EpiWatch→KhSH dm2026/DMCE03, EduSim→AIMCNFE04, DrugTrace→MedLife 2027.
- Status → `in registration (user, 2026-12-15)`; left ready-to-submit / awaiting queue; MS# `در انتظار شماره از سامانه`.
- Registry IDs: `fa-dmce03-epiwatch`, `fa-aimcnfe04-edusim`, `fa-medlife2027-drugtrace`.
- Packs: `docs/medical-articles/{4-epiwatch-khsh-dm2026,5-edusim-aimcnfe04,6-drugtrace-medlife2027}` (Library).
- English `2-NEW-DEC15/{epi-watch,edu-sim,drug-trace}` journal drafts left untouched (still unregistered).
- Script: `scripts/sync_persian_medical_second_papers_in_reg_dec15.py`. Excel: `exports/articles/latest.xlsx` overwrite. No portal Submit.

