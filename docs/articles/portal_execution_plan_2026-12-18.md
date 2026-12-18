# Journal portal execution plan — 2026-12-18

Scope: continue article correction and resubmission work, excluding the user's explicitly excluded item 1.

## Verified author-return cases

### Reliability Engineering & System Safety — two manuscripts
Source: Gmail thread `1a282583f9771d22`, messages dated 2026-12-17.
- Digital-Twin Drift Monitoring with Conformal Residual Bands on NASA PCoE Battery Ageing Cycles: Leave-One-Cell-Out and Cross-Batch External Validation
- Event-Centered Pump Fault Prognosis on Real Sensor Streams with External Validation on UCI Hydraulic Pump Leakage Labels
- Editorial requirements for each: abstract 100–200 words; complete reference list; sequential page numbering.
- Portal route: https://www.editorialmanager.com/jress/ → Submissions/Revisions Sent Back to Author → Edit Submission/Revision → Attach Files → Build PDF for my Approval → inspect and approve.
- Do not approve until the revised manuscript and generated PDF have been checked.

### Energy Reports — three manuscripts
Sources: Gmail threads `1a28014b401c7e8b`, `1a28012f6977d28a`, `1a28011fa5e617b8`, dated 2026-12-16.
- EGYR-D-26-05442 — Previous-Year Hourly Electricity Forecasts the Next Year: Building-Wise Conformal Intervals on One Site of Building Data Genome Project 2
- EGYR-D-26-05441 — Conformal Forecast Intervals for Crude-Oil Inventories: Weekly US Data as a Proxy for Terminal-Level Monitoring
- EGYR-D-26-05440 — Field-grouped sets for historical enhanced-oil-recovery families
- Editorial requirements: for every author, provide a valid official institutional email in EM metadata and manuscript matching the affiliation; if genuinely unaffiliated/independent, use “Independent Researcher” and a valid non-institutional email; if a student without institutional email, disclose student status in cover letter and set Academic Degree(s) to “Student”. A personal login email may remain the EM login and may be included as an additional contact. All coauthors must complete authorship confirmation. Format single-column, add line numbers, and embed tables/figures in main text.
- Author-provided organizational details for the user's energy-related papers: PetroPalaToos, Iran; organizational contact email: `info@petropala.com`. This is the user's declared organization/contact detail, not independent verification of legal entity naming, active mailbox status, employment/appointment, or coauthor affiliations. Before entering it as the submitting/corresponding author's institutional email and affiliation, match the exact official English legal name and confirm the mailbox is active and that the author is entitled to use this affiliation. Do not apply it to coauthors automatically.
- Do not invent institutional email addresses, affiliations, student status, or coauthor confirmations. Verify every author's actual status and active email before changing metadata.

## Author-provided organizational details by research domain
- Energy / oil and gas papers: PetroPalaToos, Iran; author's stated role: **Chairman of the Board**; organizational email: `info@petropala.com`.
- Medical papers: Parsa International Group, Türkiye; author's stated role: **Founder**; organizational email: `info@parsaint.group`.
- The author supplied these roles and organizational details on 2026-12-18. Use the role-appropriate affiliation wording in the corresponding author's metadata/manuscript (for example, “Chairman of the Board, PetroPalaToos” for the energy portfolio and “Founder, Parsa International Group” for the medical portfolio), but verify the exact registered/legal English organization name and active email address before final portal submission. A leadership/founder title does not by itself establish that every paper was conducted under that organization's auspices; apply only where the affiliation is truthful and relevant to the work.
- Do not overwrite coauthor affiliations or apply the user's organization/contact email to coauthors. Preserve each coauthor's own verified institution and email.

## Important operational limits
- A correction request is not a scientific rejection. Preserve the existing manuscript IDs; do not create duplicate submissions.
- Rebuild the PDF and inspect it before any final author approval.
- A portal action is complete only after the portal confirms the saved metadata, rebuilt PDF, or submission status.
- The connected tools available in this session support Gmail and GitHub, but do not expose an interactive browser for logging into Editorial Manager. Therefore no portal login, profile mutation, file upload, PDF approval, transfer acceptance, or final submission has been performed in this run.
- Prior workflow constraints remain in force: for NET, complete only the existing transferred submission, do not create a parallel submission, and hold final approval until manuscript, cover letter, and PDF are checked. Do not accept transfer invitations without an explicit destination decision.
- Never store passwords or one-time login links in this repository.

## Next execution order
1. Prepare and validate the two RESS manuscript corrections (abstract word count, complete references, sequential page numbering).
2. Prepare and validate the three Energy Reports packages (verified author identity/affiliation/email, single-column layout, line numbering, embedded tables/figures, coauthor confirmation).
3. After the corresponding portal sessions are available, update only verified author metadata, upload the corrected files, rebuild PDFs, inspect them, and submit/approve the existing returned records.
4. Continue remaining rejection/transfer triage only against the verified manuscript and editorial evidence.


## Verified follow-on actions — 2026-12-18

### Author identity and domain-specific affiliation
- Energy / oil and gas papers: **Chairman of the Board, PetroPalaToos, Iran**; institutional contact supplied by author: `info@petropala.com`.
- Medical papers: **Founder, Parsa International Group, Türkiye**; institutional contact supplied by author: `info@parsaint.group`.
- The author's personal contact/login address `oil.ms.sohrabi@gmail.com` may remain as a secondary contact where the journal permits it. Apply the organizational email only to the corresponding author; verify active mailbox and exact legal English organization name before final portal save. Do not copy the user's affiliation/email onto coauthors.

### RESS — manuscript source corrections prepared, Word files still pending
The two source Markdown files were corrected in the public manuscript archive repository `parsasohrab1/articles-manuscripts`:
- Battery / TwinDrift: revised abstract = 131 words; source references added; author affiliation/email changed to PetroPalaToos; personal Gmail retained as secondary contact.
- Pump / PumpPrognosis: revised abstract = 126 words; source references added; author affiliation/email changed to PetroPalaToos; personal Gmail retained as secondary contact.
- Important evidence limits now stated in the abstracts: TwinDrift's held-out B0018 result (n=132, MAE 0.093 Ah, coverage 0.970) contrasts with poor 29-cell external results (macro-MAE 0.529 Ah; macro-coverage 0.308). PumpPrognosis' primary event-centred set (n=3,500) has F1 0.300 and ROC-AUC 0.500 with all windows alerted; replay catches 3/7 BROKEN events; the UCI temporal external result is stronger (n=331, F1 0.923, ROC-AUC 1.000). Do not conceal these limitations.
- Provenance caveats: the current TwinDrift download script uses a third-party mirror rather than downloading the NASA PCoE ZIP directly; the primary PumpPrognosis stream comes from a public GitHub repository with no peer-reviewed dataset citation in its README. Both caveats must remain visible until independently reconciled.
- Binary Word files (main, anonymised, title-page, abstract and cover-letter DOCX) were not rebuilt in this environment. Therefore the source edits do **not** make either RESS package upload-ready. The next steps remain DOCX rebuild, sequential page numbering, Word/PDF render-and-inspect, then replacement in the same RESS records after the author portal session is available.

### Energy Reports — three existing returned records
- `EGYR-D-26-05442` — Previous-Year Hourly Electricity Forecasts the Next Year.
- `EGYR-D-26-05441` — Conformal Forecast Intervals for Crude-Oil Inventories.
- `EGYR-D-26-05440` — Field-grouped sets for historical enhanced-oil-recovery families.
Their repository META records now contain the corresponding-author details supplied by the author (Chairman of the Board, PetroPalaToos, Iran; `info@petropala.com`; personal Gmail as secondary). The source package files/cover letters and Editorial Manager fields have **not** yet been changed. Keep the existing submission IDs and do not register duplicates. Coauthor emails and confirmations must be verified independently.

### Additional urgent returned/admin records
- **WRENG-8084** — ASCE Journal of Water Resources Planning and Management. Final reminder on 2026-12-18; complete the existing Sent Back record by **2026-12-25**. The reminder does not contain the itemized checklist; retrieve it in Editorial Manager Correspondence. Do not withdraw/delete/re-register by default.
- **HEENG-7366** — ASCE Journal of Hydrologic Engineering. Reminder on 2026-12-18; deadline **2027-01-01**. Complete the existing Sent Back record only after retrieving the portal correction list. The legacy `adwr-jhe-upload/برای-ثبت` package is marked SUPERSEDED and must not be uploaded. The newer `retargeted-q1/adwr-jhe/برای-ثبت` package targets **Journal of Hydrology**, not ASCE JHE, and its META states not to also submit the ASCE JHE study. Resolve this journal/record conflict before using that alternate package; it is not a valid replacement file set for HEENG-7366.
- **Chemical Engineering Research and Design — methanol/reformer manuscript**. Editorial office requested institutional email on the author account, manuscript, and cover letter by **2026-12-24**. The 2026-12-14 acknowledgement did not yet assign a manuscript ID. The old `eign-methanol-upload` package is explicitly SUPERSEDED (new target CEJ) and must not be uploaded. A same-title CEJ record was rejected on 2026-12-17; confirm the actual files and active CHERD record before any further upload to avoid a simultaneous/duplicate-submission problem. The CHERD portal change itself has not been made.

### New medical decision and transfer hold
- `IJMEDI-D-26-07763` — International Journal of Medical Informatics, decision dated 2026-12-18. Rejected before peer review for insufficient methodological novelty and validation: only two passing unit tests; no end-to-end interoperability, data-integrity, performance, usability, or real healthcare deployment evidence.
- A separate optional transfer invitation exists but is **not accepted**. The exact same title appears on the active registry as `GEOEN47915`, acknowledged by Journal of Petroleum Science and Engineering on 2026-12-12, before IJMI acknowledgement on 2026-12-14. Treat this as a possible simultaneous duplicate/journal mismatch until the two manuscripts and portal statuses are compared. Do not accept transfer or make a further submission meanwhile.

### Registry and execution status
- `data/articles_gmail_decision_audit_2026-12-17.json`: 50 verified decision records, with WRENG/HEENG/CHERD reminders tracked separately as operational alerts.
- `data/articles_correction_tasks.json`: 107 tasks total; 76 open; 31 closed. WRENG due date corrected to 2026-12-25; HEENG and CHERD tasks added; IJMI duplicate/transfer hold added.
- `data/articles_registry_rows.json`: 174 rows after reconciliation. Status counts: 55 awaiting peer review (unchanged), 42 awaiting registration, 8 returned for author corrections, 45 technical/novelty/validation rejections, 13 editorial/fit/priority rejections, 3 unspecified rejections, 1 administrative rejection, 4 transfer offers pending decision, 1 completed transfer, and 2 registered records requiring host change.
- These generated-registry counts reflect the current repository snapshot, not an assertion that every Gmail decision in the account has been fully audited. The user's excluded group of 55 awaiting peer review remains untouched.
- The worklist mirror is synchronized with the 107 task records.

## Portal access limitation
No interactive Work/Cloud Browser is attached to the tools available in this conversation. Consequently no Editorial Manager login, account/profile edit, manuscript upload, PDF build/approval, resubmission, transfer acceptance, withdrawal, or final submission has been performed. All portal steps above remain pending until an authorized browser session is connected and the portal confirms the action.
