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

## ASCE WRENG corrections added after full email-thread review — 2026-12-18

### WRENG-8084 — final deadline 2026-12-25
The 2026-12-10 correction notice (1a2609d08181ad68) requires continuous line numbering, double-spaced single-column layout, a separate Data Availability Statement matching the answer selected in the portal, and an author/affiliation byline on page 1. The 2026-12-18 final reminder (1a287c9cfea0fb02) gives one final week before withdrawal.
The 2026-12-09 assignment email (1a25ad4af03cbaf0) lists two separate author entries: “Mohammad Sohrabi” and “Mohammad Parsa Sohrabi”, with highly overlapping contribution roles. This may be a duplicated identity entry, but it is not safe to silently merge or delete an author. Verify whether these refer to one person or two distinct contributors before changing the author list/byline or approving the rebuilt PDF.

### WRENG-8096 — deadline 2026-12-30
A reminder dated 2026-12-16 (1a27d78aa726c319) gives two weeks before withdrawal. The corrections are continuous line numbering, double-spaced single column, Data Availability Statement matching the portal response, exact EM/byline author order, no more than 12 main manuscript figures, and all figures cited in the text must be present. [2026-12-30 reconciliation] CMPB-D-26-10842 was declined for insufficient novelty on 2026-12-27; transfer was suggested, not confirmed. IMU-D-26-01039 was rejected 2026-12-14. WRENG-8096 live portal status is unverified; the 2026-12-16 two-week withdrawal warning points to approximately 2026-12-30, no cutoff hour or actual withdrawal confirmed. Check current status and compare actual files/other active records (including distinct WRENG-8084) before choosing one exclusive route. User deferred this paper as the next correction, not a withdrawal. No upload, approval or new submission until the author chooses the route and overlap is reconciled.

### WRENG-8097 — deadline 2026-12-30
The 2026-12-15 correction notice and 2026-12-16 reminder (1a278c927afe11c3, 1a27d78abff2e019) require line numbers, double-spaced single column, a Data Availability Statement consistent with the portal, disclosure of the previous ASCE submission with exact prior manuscript ID, and all figures cited in text. Same exact title is also recorded as HEENG-7366, HEENG-7369 and HYDROL91215. HEENG-7366 was itself Sent Back on 2026-12-18. Compare actual file/version contents and portal status, select a single exclusive host, and do not modify the other current peer-review records (55-item excluded cohort).

### HEENG-7366 — deadline 2027-01-01
The 2026-12-18 reminder (1a287c8fa29147be) explicitly confirms Sent Back to Author and allows two weeks. It does not disclose itemized corrections; retrieve those from the existing portal Correspondence. The same exact title also appears as HEENG-7369, WRENG-8097 and HYDROL91215. Hold uploads and resubmission until records/files are compared and one exclusive host is selected. The superseded adwr-jhe-upload package must not be used; the newer retargeted-q1/adwr-jhe package targets a different journal.

## Latest source reconciliation and Excel regeneration
- data/articles_email_status.json updated to include detailed WRENG-8084 / HEENG-7366 Sent Back evidence, plus WRENG-8096 / WRENG-8097 correction evidence.
- data/articles_worklist.json queue = 19; correction-task mirror = 110.
- data/articles_correction_tasks.json = 110 tasks; 79 open and 31 closed. Deadlines: WRENG-8084 2026-12-25; WRENG-8096 2026-12-30; WRENG-8097 2026-12-30; HEENG-7366 2027-01-01; CHERD 2026-12-24.
- Gmail decision/correction audit now contains 54 records. This remains an incremental audit, not a full scan of all matching Gmail threads.
- Registry rebuild Actions run 50253798450 completed successfully (run URL: https://github.com/parsasohrab1/i-petro/actions/runs/50253798450). It regenerated and committed exports/articles/latest.xlsx, data/articles_registry_rows.json and data/articles_correction_tasks.json. Verified output: 174 rows, updated 2026-12-18 08:07 UTC; workbook exists on main.
- The 55 awaiting-peer-review records remain excluded and unchanged.

### Verified generated registry snapshot — 2026-12-18 08:07 UTC
- Total rows: 174.
- Status counts: 55 awaiting peer review (unchanged); 42 awaiting registration; 9 returned for author corrections; 44 technical/novelty/validation rejections; 13 editorial/scope/priority rejections; 3 unspecified rejections; 1 administrative rejection; 4 transfer offers pending author decision; 1 completed transfer; 2 registered records requiring host change.
- The 55 awaiting-review records remain untouched; some names in duplicate-conflict notes may refer to those records, but they were not edited.
- Current correction-task file: 110 total, 79 open, 31 closed. Worklist queue: 19; correction-task mirror: 110.
- Generated workbook: exports/articles/latest.xlsx, blob SHA eeae4c03d87f524b2a31495860416b44ebb4b296. Generated registry JSON SHA 32217cbeda432187614354d97c8128d928dd080c; correction task mirror SHA c912d97ab8eec3498fcba1136c81d1857cfaaa0a.
### Excel deadline-column enhancement — verified 2026-12-18
- The Excel builder now attaches each correction task's due date to its article row and writes an additional column: «مهلت اقدام».
- The corrected builder changes are in agent/articles_correction_tasks.py and agent/articles_registry_xlsx.py.
- GitHub Actions run 50254173555 completed successfully (https://github.com/parsasohrab1/i-petro/actions/runs/50254173555).
- Verified latest workbook exports/articles/latest.xlsx (blob SHA 67fb945ffbb444f1c76e98ec7f378872e2676d72) and registry JSON (SHA c0c7220f53f5ffb31be426241187d7fe5903e0aa); 174 rows, updated 2026-12-18 08:09 UTC.
- The «مهلت اقدام» column shows WRENG-8084 = 2026-12-25; WRENG-8096 = 2026-12-30; WRENG-8097 = 2026-12-30; HEENG-7366 = 2027-01-01.
