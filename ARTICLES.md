# Articles under iPetro

The journal manuscript archive is a **subset of i-petro**, not a parallel status system.

| Layer | Location | Role |
|---|---|---|
| Dashboard status | i-petro → Articles (`overview` / `sent`) | Single mirror of every article: اقدام‌نشده / در دست انجام / انجام‌شده |
| Email sync | `data/articles_email_status.json` | Latest portal mail to `oil.ms.sohrabi@gmail.com` |
| Worklist | `data/articles_worklist.json` | One-by-one fix → reupload → host-journal register |
| Manuscript files | `articles/` submodule → [articles-manuscripts](https://github.com/parsasohrab1/articles-manuscripts) | Word/PDF per product + `submission-archive/portal-ready/` |

Clone with submodules:

```bash
git clone --recurse-submodules https://github.com/parsasohrab1/i-petro.git
# or later:
git submodule update --init --recursive
```

Reject rule (dashboard): rejected → extract reason → rewrite from product manuscript → register **from scratch** at host journal. All of that is tracked only in the i-petro Articles tab.

Latest mirror (9 Dec 2026, afternoon): CO2 storage is registered at International Journal of Greenhouse Gas Control as JGGC-D-26-01307. Do not submit it again. Energy Reports holds EGYR-D-26-05440 (EOR), EGYR-D-26-05441 (crude inventory) and EGYR-D-26-05442 (previous-year electricity). ASOC-D-26-22354 is the AquiferGuard title. JAMIA `amiajnl-2026-021633` is back with the author on the same record. The organized manuscript archive is [articles-products-dev](https://github.com/parsasohrab1/articles-products-dev).

### Rejected → re-register package
- Audit: `data/articles_reject_audit.json` (collection check: all rejected MSS found)
- Package: `articles/submission-archive/rereg-from-scratch/` (19 folders; each has `REWRITE-*.docx` from product repo + prior portal file)
- Worklist: `data/articles_worklist.json` (`mode: reregister_all_rejects_from_scratch`)
