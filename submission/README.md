# Submission package — Results in Engineering (RINENG)

Manuscript: **Operational Flight-Delay Risk Classification on Full BTS On-Time
Performance: Temporal, Carrier-Held-Out, and Cross-Season Validation with Daily
Replay**

Author: Mohammad Parsa Sohrabi (sole author, corresponding author,
oil.ms.sohrabi@gmail.com)

## Contents (`submission/`)

| File | Description |
|---|---|
| `Manuscript_FlightDelay_RINENG.docx` | Revised manuscript, fully rewritten for RINENG, with continuous line numbering (lines 1-204) |
| `Manuscript_FlightDelay_RINENG.pdf` | PDF rendering of the same manuscript with line numbers |
| `Title_Page_RINENG.docx` | Editable title page (author, affiliations, corresponding author, article stats) |
| `Highlights_RINENG.docx` | 5 highlights, each <= 85 characters (Elsevier requirement) |
| `Declaration_of_Interests_RINENG.docx` | Declaration of interests, funding, AI use, signature block |

## Changes vs. previous draft

- Rewritten as a standard scientific article (Abstract, Keywords, Introduction,
  Data and Methods, Results, Discussion and limitations, Conclusions,
  Declarations, References) targeted at Results in Engineering.
- Removed all internal submission notes (journal routing notes, dual-submission
  notes, internal TRL scoping reminders) from the manuscript text.
- All numeric claims preserved exactly from the executed pipeline
  (`results.json`): Jan 527,197 rows / Jul 585,058 rows; temporal holdout
  accuracy 0.815 / AUC 0.620; July external test accuracy 0.722 / AUC 0.645;
  leave-one-carrier-out mean AUC 0.627 (12 carriers); replay: 14 days, mean
  latency 1304 ms, p95 1628 ms, mean daily AUC 0.624, drift std 0.033,
  0 fit failures, 0 high-delay low-skill alerts.
- Continuous line numbering added to the manuscript (DOCX section property +
  PDF render).
- Companion documents required by Editorial Manager generated (Title Page,
  Highlights, Declaration of Interests).

## Source pipeline

https://github.com/parsasohrab1/articles-FlightDelay
