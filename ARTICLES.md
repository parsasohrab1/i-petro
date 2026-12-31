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

### SmartTriage revised pack for Intelligence-Based Medicine (21 Dec 2026 Asia/Tehran)
- Executor: external AI agent (Z.ai sandbox). No portal action taken; board JSONs untouched.
- Pack: `articles-products-dev -> smart-triage-ibmed/` (00-README-SUBMIT.txt + META.json + REJECT_REMEDIATION.json + 6 DOCX incl. revision report + figures/fig1-fig4).
- Code repo `inno-medical-triage`: added `docs/paper/PAPER_MANUSCRIPT.md` + `docs/paper/figures/` (same-day commit).
- Numbers re-reproduced from `validate` (v0.4.0, commit 0ad4223); figures computed from actual outputs; JIMH-era traces removed; TRL-4 synthetic-only scope kept.
- Dual-submission guard: smart-triage already registered as `IJMEDI-D-26-07707` (2026-12-12, `registered_do_not_resubmit`). Resolve that registration (continue review or withdraw) before any Submit at Intelligence-Based Medicine. Pack status stays `pack_ready`.


### 2026-12-28 verified editorial audit and development evidence
- [Article master audit](https://github.com/parsasohrab1/articles-products-dev/blob/e7a8dac66deb8ca6d98ccfb6fe8450567fd7cc87/audits/editorial-audit-2026-12-28.md). Source summary and operational tasks in `data/articles_editorial_audit_2026-12-28.json`.
- WRENG-8097: clarification request sent; awaiting exact earlier ASCE record, no resubmission/withdrawal.
- iEMS steel and ControlTune measured dryer benchmark verified with chronologically separated test sets, with explicit TRL4 ceiling. No TRL5 declaration; relevant-environment validation still required.

- Additional [ClinCal four-site real-data experiment](https://github.com/parsasohrab1/articles-ClinCal/commit/f4dbcdd946b2e185d911ab3c7041a22ac72ea9dc). Three products now have fresh measured training/evaluation evidence. Five older decisions reconciled; 13 legacy record conflicts flagged in the audit. Master [supplement](https://github.com/parsasohrab1/articles-products-dev/commit/93596c1cf5e82cff169f3cfda58c6b5f34188ad3).

- Continuation (2026-12-28): three additional real-data experiments (Smart Triage, OmicsGuard, TeleCare-AI), TRL4 ceilings only, 12 saved model artifacts. Two new Geoenergy scope rejections verified, red-list observed; candidate journals documented, not submitted. [Master audit](https://github.com/parsasohrab1/articles-products-dev/commit/c0b58b7c9c5369dba5a91b5f99ef421c1b2a03bd). LeakGraph source acquisition blocked HTTP 403; required action recorded.


### 2026-12-31 — HydroGate research continuation

- HYDROL91215: 31 Dec rejection for novelty; product evidence https://github.com/parsasohrab1/articles-hydrogate-streamflow/commit/fa88ca676d1f0787cca124b8a91cf2bf1e208e95; manuscript revision draft https://github.com/parsasohrab1/articles-products-dev/commit/d5a988539fb2c8ab4bcb9dbf996dd8cf244e488d; TRL 4 benchmark ceiling, no final submission. Related ASCE exclusivity and relevant environment pilot unresolved.
- Full action queue at `data/articles_remediation_queue_2026-12-31.json` (191 registry records, not all completed). Original performer and correction executor preserved.
