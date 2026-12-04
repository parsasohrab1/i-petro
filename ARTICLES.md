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

Reject rule (dashboard): rejected → extract reason → rewrite correctly → upload new version → register at host journal. All of that is tracked only in the i-petro Articles tab.
