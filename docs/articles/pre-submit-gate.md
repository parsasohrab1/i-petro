# جلوگیری از بروز مشکلات مشابه در ثبت‌های آتی

Pre-submit rejection-prevention gate. Living checklist for every future article pack.

**Author on every title page and cover letter:** محمد پارسا سهرابی (Mohammad Parsa Sohrabi).

**Canonical copy:** `docs/articles/pre-submit-gate.md` in `parsasohrab1/i-petro`, with machine-readable rules in `docs/articles/pre-submit-gate.json`. The Library file `docs/articles/pre-submit-gate.md` is the same text.

A pack is not READY-TO-SUBMIT, and nobody starts portal registration, until this command exits 0:

```bash
python -m agent pre-submit-gate check --pack path/to/pack
```

That writes `<pack>/PRE-SUBMIT-GATE.json` and a `Pre-submit gate: PASS` block in `<pack>/CHECKLIST.md`. Exit 1 means do not register. `warn` rules do not block; every seeded rule is `block`.

Say **maturity level 5**. Do not write a technology-readiness label; the checker rejects the label this pipeline forbids.

## When agents run it

1. After the manuscript and product are rewritten, and before any portal registration, including a registration that stops at a password.
2. On the daily rejected-articles run, once per paper, in parallel with the other papers. See `docs/articles/daily-automation-prompt.md`.
3. Again after a fix, until the command exits 0.
4. When a new decision letter states a failure mode that is not already a rule below, append a rule the same day. Quote the letter. Do not invent journal policy.

`python -m agent pre-submit-gate lint` must pass after any edit to the markdown or the JSON. Rule ids in `### PSG-NNN` headings and in the JSON are the same list.

Stop at passwords, 2FA, ORCID OAuth, and payment. Record those as user-only. ORCID in the checklist stays `user-only`.

## JOURNAL.md markers

The checker reads these headings and lines. Other prose can sit around them.

```markdown
Target journal: Journal Name
Revision of: none
Affiliation: affiliation already used for this study

## Aims and scope
Quote: "paste a sentence from the journal's current aims page"
Source: https://journal-aims-page

## Why this paper fits
One short paragraph that uses the journal's own domain words for this paper.

## APC
APC decision: subscription
Open Choice: decline
Payment before acceptance: no

## Prior rejections
- none

## Novelty versus prior work
Named prior work: Author et al., Year, what they already did; Author et al., Year, what they already did
Delta: This manuscript adds one concrete difference those papers do not report.

## Maturity
Level: maturity level 5
Public data: Dataset name | https://dataset.example | licence | accessed 2026-12-16
Reproduce: `python run.py`
Results file: results.json
Baselines: named baseline
Statistics: test name
Limits: This study does not show field deployment or clinical use.

## Design framing
Framing: empirical

## Significance
Who acts: the person who would change a decision
Measured comparison: the measured difference that supports that action

## Claims
Attributions: public dataset and the methods cited in the manuscript
Simulation or synthetic labelled: yes
```

`APC decision` may be `subscription`, `no-apc`, or `waiver`. A waiver needs an `http` URL in the APC section.

`Revision of:` is `none` or a manuscript id. A prior rejection line is `- MS-ID | Journal name | reason`, or `- none`.

Returning to a journal that already rejected this manuscript fails, unless the prior section says `Revision invited: yes` for a journal that still accepts revisions. A scope rejection can instead record both `Scope change since rejection: yes` and a `Scope change note:` of at least a sentence. Computer Communications will not reconsider `COMCOM-D-26-05668` even then. A different future manuscript is not that ban: the same letter welcomes future work.

`Statistics: not applicable: <reason>` is allowed when the reason is explicit.

PSG-015 reads the manuscript, the title page, and the JOURNAL preamble. An aviation delay-operations paper (flight delay, on-time performance, carrier hold-out) or an NTSB language-model claim paper (NTSB together with a language model, an LLM, or field values) must not name Safety Science unless `Quote:` covers that class. A general safety sentence does not. PSG-016 reads the same study files. Journal of Integrative Medicine requires `Quote:` to contain "integrative medicine" and a manuscript that describes an integrative, traditional, complementary, herbal, or acupuncture study. Pharmacogenomics and imaging-quality manuscripts fail.

PSG-017 blocks Chemical Engineering Journal while a pack is still design-only or below maturity level 5 (CEJ-D-26-67548 methanol novelty desk-reject). PSG-018 blocks a second live manuscript at the same journal (JCLEPRO-D-26-42982 duplicate of 42794). PSG-019 requires an under-50% sibling rewrite attestation only when same-journal sibling ids exist (IJMEDI-D-26-07827/07809); `Same-journal sibling manuscript ids: none` passes. PSG-020 blocks IJMEDI for MRI volumetrics unless the aims Quote covers imaging and requires IJMEDI author-guide checklist lines. PSG-021 requires declining blind Elsevier transfer clicks unless a named transfer-target scope fit is recorded (POTE-D-26-01482). PSG-022 refuses European Cytokine Network for computational cytokine protocol packs unless the aims Quote covers experimental cytokine-network work (Linda Qu, 2026-12-17).

## CHECKLIST.md markers

```markdown
## Dual submission
Live manuscripts: none
Design-study twin: none

## Same-journal siblings
Other live manuscripts at this journal for this study: none

## Elsevier transfer
Elsevier transfer offer: none

When accepting a transfer, add to JOURNAL.md preamble: `Transfer target journal:`, `Transfer target aims quote:`, and `Transfer target fit:` (or `## Why this transfer target fits`). Do not reuse the source journal aims Quote.

## Sibling manuscripts
Same-journal sibling manuscript ids: none
Textual overlap attestation: not applicable
Sibling manuscript ids reviewed: n/a
Sibling distinctness note: not applicable for non-IJMEDI packs

## IJMEDI author guide
IJMEDI abstract within word limit: yes
IJMEDI summary table per guide: yes
IJMEDI one-column manuscript: yes

## Open portal items
Sent back / Incomplete / Waiting Approval: none

## Upload identity
Cover letter is not the manuscript: yes
Portal URL matches JOURNAL.md: yes
ORCID: user-only
Affiliation stated: yes
Manuscript numbers match results file: yes
Manuscript format matches journal guide: yes
Figures come from the results file: yes
```

`Live manuscripts` may be `different study: <id>` when the other file is not this study. `Design-study twin` may be `not live: <id>` or `different study: <id>`. Anything still live fails the gate. Withdrawing it is user-only.

`Sent back / Incomplete / Waiting Approval` must be `none`. If a portal item is open, leave the id in that line so the gate fails and the morning report shows the user-only step.

Also include a manuscript file whose name contains `manuscript` and not `cover`, a separate cover file, a declaration file, a title-page file with both author-name forms, and at least one figure (png, jpg, svg, tif, or a pdf with `fig` in the name). `Results file` is a pack-relative path to non-empty JSON.

## Append a rule after a new rejection

1. Read the decision letter. If an existing rule already covers that sentence, do not add a duplicate. You may add the manuscript id to that rule's `sources` in the JSON.
2. If the letter says the journal will not consider resubmission of the rejected manuscript, add a `no_resubmission` object. Do not add one from a transfer offer or from a scope sentence alone.
3. Save a small JSON file:

```json
{
  "rule": {
    "id": "PSG-017",
    "severity": "block",
    "title": "Short English title",
    "title_fa": "عنوان کوتاه",
    "fail_mode": "What the letter said, in one sentence.",
    "how_to_fix": "What the next pack must contain.",
    "required_evidence": ["JOURNAL.md or CHECKLIST.md line the checker already knows"],
    "checks": ["aims_and_scope"],
    "sources": [
      {
        "manuscript_id": "MS-ID",
        "journal": "Journal name",
        "date": "YYYY-MM-DD",
        "kind": "decision_letter",
        "quote": "short quote from the letter"
      }
    ]
  }
}
```

`checks` must already exist in `agent/pre_submit_gate.py`. A new mechanical check is a code change in the same pull request, with a test. Registry notes that are not the letter use `recorded_reason` and `"kind": "registry"` instead of `quote`.

A scope or suitability letter that rejects a class of paper at one journal is its own block rule. PSG-001 does not already cover that class on a first submission. The new check refuses that journal for that class unless `Quote:` covers the class. PSG-015 through PSG-022 are that kind of rule for the 16–17 Dec 2026 Gmail rejects. Do not append them again.

4. Run:

```bash
python -m agent pre-submit-gate append --rule path/to/new-rule.json
python -m agent pre-submit-gate lint
```

5. Commit the markdown and the JSON together.

## Rules

### PSG-001 — Journal scope fit

**عنوان:** تناسب دامنهٔ ژورنال

**شدت / severity:** block

**حالت شکست / fail mode:** The topic sat outside the journal's aims, or a transfer offered a journal that does not publish this work.

**شاهد لازم / required evidence:** Aims quote and URL, a fit paragraph, and no silent return to a journal that already rejected this manuscript for scope.

**منبع / sources:**

- GEOEN47720, decision letter 2026-12-03: "your manuscript's topic falls outside of this journal's scope." The same letter says the journal's scope changed in the rebrand from Journal of Petroleum Science and Engineering.
- NETJOURNAL-D-26-02676 was an oil and gas field telecom design study sent to Nuclear Engineering and Technology. That letter states a quality-standard rejection; the venue mismatch is the pipeline diagnosis, not an "out of scope" sentence in the letter.
- Registry reasons, not letter quotes: JBI-26-4453 outside scientific scope; pr-2026-011017 outside scope and the unsolicited review was not aligned; EPSR-D-26-12747 content does not match journal interests; EGY-D-26-28952 out of scope; ADVEI-D-26-13657, ADVEI-D-26-13653, and ADVEI-D-26-14021 out of Advanced Engineering Informatics scope.

**چگونه اصلاح شود / how to fix:** Quote the current aims and match the paper to them. After a scope rejection, choose another journal unless the paper changed and the scope-change lines say how.

**بررسی ماشینی / checks:** aims_and_scope, why_this_paper_fits, scope_journal_not_repeated

### PSG-002 — Empirical study, not a design-only manuscript

**عنوان:** مطالعهٔ تجربی، نه فقط طرح

**شدت / severity:** block

**حالت شکست / fail mode:** NETJOURNAL-D-26-02676, Man Gyun Na, 2026-12-15: "your manuscript does not reach the required quality standard of this journal and we must therefore reject it." The title in that letter is "A Design Study." There were no reviewer reports. The product was README-only, with no measured results.

**شاهد لازم / required evidence:** `Framing: empirical`, a reproduce command, and `results.json` from the run.

**چگونه اصلاح شود / how to fix:** Rebuild the study as an empirical evaluation before registration. A design-study twin that is still live is PSG-010, not a second copy of this paper.

**بررسی ماشینی / checks:** not_design_study_only, reproduce_command, results_json

### PSG-003 — Maturity level 5 on real public data

**عنوان:** سطح بلوغ ۵ روی دادهٔ عمومی واقعی

**شدت / severity:** block

**حالت شکست / fail mode:** The same design-study pack had no real public run. Other packs had to keep synthetic or simulation limits visible (TeleCare AIIM-D-26-07903; GridGuard EPSR-D-26-12747, no open PMU/SCADA validation).

**شاهد لازم / required evidence:** `Level: maturity level 5`, public dataset name, URL, licence, access date, and no forbidden maturity label in the pack.

**چگونه اصلاح شود / how to fix:** Download a real public dataset, record the four data fields, and drop claims the run cannot support.

**بررسی ماشینی / checks:** maturity_level_5, public_data, no_forbidden_maturity_token

### PSG-004 — Baselines and a recorded comparison

**عنوان:** خط مبنا و مقایسهٔ ثبت‌شده

**شدت / severity:** block

**حالت شکست / fail mode:** NETJOURNAL-D-26-02676 had no baselines or statistical comparison. CR-METHODS-D-26-00833 was recorded as needing greater conceptual advance and quantitative benchmarking.

**شاهد لازم / required evidence:** `Baselines:` and `Statistics:`.

**چگونه اصلاح شود / how to fix:** Run at least one named baseline. Record the test, or why a test does not apply.

**بررسی ماشینی / checks:** baselines, statistics

### PSG-005 — Figures from the run

**عنوان:** شکل‌های حاصل از اجرا

**شدت / severity:** block

**حالت شکست / fail mode:** Packs were missing figure files, or leak-detection claims were not tied to measured figures (ENVSOFT-D-26-04512 remediation).

**شاهد لازم / required evidence:** At least one figure file, the results JSON, and `Figures come from the results file: yes`.

**چگونه اصلاح شود / how to fix:** Export figures from the run that produced `results.json`. Do not draw a figure the file does not contain.

**بررسی ماشینی / checks:** figures, results_json, upload_identity

### PSG-006 — Novelty against named prior work

**عنوان:** نوآوری در برابر کارهای قبلیِ نام‌برده

**شدت / severity:** block

**حالت شکست / fail mode:** COMCOM-D-26-05668, Carla Fabiana Chiasserini, 2026-12-15: "in light of prior work, the novel contribution of the paper appears to be limited." Registry records of the same pattern, not all of them letter quotes: NETJOURNAL-D-26-02604 insufficient novelty; ADVEI-D-26-14089 insufficient informatics novelty; ADVEI-D-26-14095 insufficient novelty; ESWA-D-26-47625 novelty; JMADE-D-26-08860 contribution too incremental; ANUCENE-D-26-01912 not admitted to peer review; NPP pack note of insufficient novelty versus prior NPPAD use.

**شاهد لازم / required evidence:** Two named prior works and a `Delta:` sentence.

**چگونه اصلاح شود / how to fix:** Make the delta explicit in the manuscript and the cover letter. If it is incremental, pick a journal whose contribution bar matches, and do not send that same manuscript back.

**بررسی ماشینی / checks:** novelty_prior

### PSG-007 — Do not resubmit where the journal forbids it

**عنوان:** ارسال مجدد به ژورنالی که خودش منع کرده ممنوع است

**شدت / severity:** block

**حالت شکست / fail mode:** COMCOM-D-26-05668: "Computer Communications won't consider re-submission of previously rejected manuscripts." The following sentence welcomes future work, so the ban is this manuscript, not every future paper.

**شاهد لازم / required evidence:** `Revision of:` and prior-rejection lines. The target must not be a journal that already rejected this manuscript, unless `Revision invited: yes`.

**چگونه اصلاح شود / how to fix:** Choose another journal for the rejected manuscript. Append a `no_resubmission` entry only from a letter that says so.

**بررسی ماشینی / checks:** no_forbidden_resubmission

### PSG-008 — Subscription or no-APC route

**عنوان:** مسیر اشتراک یا بدون APC

**شدت / severity:** block

**حالت شکست / fail mode:** Author preference, grounded in packs that were pointed at gold open access (JMADE-D-26-08860: do not pay the article processing charge). Elsevier's decision letters also say they will not request payment before acceptance.

**شاهد لازم / required evidence:** `APC decision`, `Open Choice: decline`, `Payment before acceptance: no`.

**چگونه اصلاح شود / how to fix:** Use the subscription or no-APC route. Decline Open Choice. A waiver needs its URL. Payment, if a portal still asks, is user-only and is not selected by the agent.

**بررسی ماشینی / checks:** apc_decision

### PSG-009 — Complete pack before ready-to-register

**عنوان:** بستهٔ کامل پیش از آمادهٔ ثبت

**شدت / severity:** block

**حالت شکست / fail mode:** Missing title page, declaration, separate cover letter, or affiliation. NETJOURNAL-D-26-02660 was the cover letter uploaded as the manuscript.

**شاهد لازم / required evidence:** The four files, both author-name forms on the title page, `Affiliation:`, and the upload-identity lines.

**چگونه اصلاح شود / how to fix:** Fill the pack template before anyone calls the pack ready. Copy the affiliation already used for that study.

**بررسی ماشینی / checks:** pack_files, author_name, upload_identity

### PSG-010 — No dual submission

**عنوان:** ثبت دوگانه ممنوع

**شدت / severity:** block

**حالت شکست / fail mode:** GEOEN47946 stayed live as the design-study twin of the routing paper. JGGC-D-26-01308 stayed live while a Journal of Process Control draft was prepared.

**شاهد لازم / required evidence:** `Live manuscripts` and `Design-study twin` lines.

**چگونه اصلاح شود / how to fix:** Do not register while a twin is live. Withdrawal is user-only.

**بررسی ماشینی / checks:** dual_submission

### PSG-011 — Manuscript file is the manuscript

**عنوان:** فایل مقاله همان مقاله است

**شدت / severity:** block

**حالت شکست / fail mode:** NETJOURNAL-D-26-02660 used the cover letter as the manuscript in the wrong portal. ADVEI-D-26-14005 was recorded as an abstract/body mismatch.

**شاهد لازم / required evidence:** Separate files and `Cover letter is not the manuscript: yes`.

**چگونه اصلاح شود / how to fix:** Match the portal URL to JOURNAL.md. Title, abstract, and highlights must describe the same study. Do not approve the wrong draft.

**بررسی ماشینی / checks:** manuscript_not_cover

### PSG-012 — Honest claims and attribution

**عنوان:** ادعای صادقانه و انتساب

**شدت / severity:** block

**حالت شکست / fail mode:** JMADE-D-26-08860 recorded originality and attribution problems. The leak-detection pack had overstated claims that the remediation had to label as simulation.

**شاهد لازم / required evidence:** `Limits:`, `Attributions:`, and `Simulation or synthetic labelled:`.

**چگونه اصلاح شود / how to fix:** Delete numbers the results file does not contain. Cite reused methods and datasets.

**بررسی ماشینی / checks:** limits_and_attribution

### PSG-013 — Scientific significance

**عنوان:** اهمیت علمی

**شدت / severity:** block

**حالت شکست / fail mode:** HYDROL90741, Okke Batelaan, 2026-12-11: "your manuscript does not have the scientific significance required by this journal and we must therefore reject it." The subject line says insufficient impact.

**شاهد لازم / required evidence:** `Who acts:` and `Measured comparison:`.

**چگونه اصلاح شود / how to fix:** State the decision the result would change, using a comparison that was actually measured. Changing the journal name is not that statement.

**بررسی ماشینی / checks:** significance

### PSG-014 — No open sent-back or incomplete item

**عنوان:** مورد بازِ Sent Back یا Incomplete نماند

**شدت / severity:** block

**حالت شکست / fail mode:** WRENG-8084 stayed Sent Back. JMGM-D-26-03651 stayed incomplete after a transfer. The process-control draft waited on withdrawal of JGGC-D-26-01308.

**شاهد لازم / required evidence:** `Sent back / Incomplete / Waiting Approval: none`.

**چگونه اصلاح شود / how to fix:** Check the portal first. An open item blocks registration. Clearing it is user-only.

**بررسی ماشینی / checks:** open_portal_items

### PSG-015 — Safety Science is not the venue for aviation delay-ops or NTSB language-model claims

**عنوان:** Safety Science جای تأخیر پرواز و ادعای مدل زبانی روی NTSB نیست

**شدت / severity:** block

**حالت شکست / fail mode:** SAFETY-D-26-05473, Georgios Boustras, Editor-in-Chief, 2026-12-16, title "Operational Flight-Delay Risk Classification on Full BTS On-Time Performance…": "your manuscript does not fit within the scope of the journal, and I must therefore reject it." SAFETY-D-26-05467, the same editor and date, title "What Share of Field Values Stated by a Language Model Match the NTSB Record?…": the same sentence. These are an aviation delay-operations paper and an NTSB language-model claim paper. The letters do not say Safety Science will refuse every future manuscript.

**شاهد لازم / required evidence:** `Target journal:` and the aims `Quote:`. When the manuscript is aviation delay-ops or an NTSB language-model claim paper, Safety Science is allowed only if that quote covers the class.

**منبع / sources:**

- SAFETY-D-26-05473, decision letter 2026-12-16: "your manuscript does not fit within the scope of the journal, and I must therefore reject it."
- SAFETY-D-26-05467, decision letter 2026-12-16: "your manuscript does not fit within the scope of the journal, and I must therefore reject it."

**چگونه اصلاح شود / how to fix:** Do not target Safety Science for this class unless `Quote:` itself covers it. For delay-ops the quote must name flight delay, on-time performance, or airline or aviation operations. For an NTSB language-model claim paper the quote must name the NTSB record or occurrence narratives and language-model or claim matching. A general sentence about safety does not cover either class. Otherwise choose another no-APC journal.

**بررسی ماشینی / checks:** safety_science_topic_class

### PSG-016 — Journal of Integrative Medicine only for an integrative-medicine study

**عنوان:** JOIM فقط برای مطالعهٔ پزشکی تلفیقی

**شدت / severity:** block

**حالت شکست / fail mode:** JOIM-D-26-01530, titled pgx-jimh, and JOIM-D-26-01531, titled media-imagingqc, Qing-hui Zhou, Managing EIC, 2026-12-15: "In light of the appropriateness of your manuscript for our journal, your manuscript has been denied publication in the Journal of Integrative Medicine." Both letters also say "On this occasion Journal of Integrative Medicine is not the most suitable outlet for your manuscript." Those titles are a pharmacogenomics manuscript and an imaging-quality manuscript, not integrative-medicine studies. The letters do not forbid resubmission in those words.

**شاهد لازم / required evidence:** When the target is Journal of Integrative Medicine, `Quote:` contains "integrative medicine" and the manuscript describes an integrative, traditional, complementary, herbal, or acupuncture study. A pharmacogenomics or imaging-quality manuscript does not pass.

**منبع / sources:**

- JOIM-D-26-01530, decision letter 2026-12-15: "In light of the appropriateness of your manuscript for our journal, your manuscript has been denied publication in the Journal of Integrative Medicine."
- JOIM-D-26-01530, decision letter 2026-12-15: "On this occasion Journal of Integrative Medicine is not the most suitable outlet for your manuscript."
- JOIM-D-26-01531, decision letter 2026-12-15: the same two sentences.

**چگونه اصلاح شود / how to fix:** Send pharmacogenomics and imaging-quality manuscripts somewhere else. Target Journal of Integrative Medicine only for an integrative-medicine study, and paste an aims quote that says integrative medicine.

**بررسی ماشینی / checks:** joim_integrative_medicine

### PSG-017 — Chemical Engineering Journal rejects design-only / low-maturity novelty desk submissions

**عنوان:** CEJ طراحی-only و بلوغ پایین را با novelty رد می‌کند

**شدت / severity:** block

**حالت شکست / fail mode:** CEJ-D-26-67548, 2026-12-17: "your submission has not reached the required standards and sufficient priority for publication in Chemical Engineering Journal." Editor comment: "Although your manuscript falls within the aim and scope of this journal, it is being declined due to lack of sufficient novelty." The eign-methanol pack was still design-only below maturity level 5.

**شاهد لازم / required evidence:** `Framing: empirical`, `Level: maturity level 5`, and manuscript text without design-only markers.

**منبع / sources:**

- CEJ-D-26-67548, decision letter 2026-12-17: "your submission has not reached the required standards and sufficient priority for publication in Chemical Engineering Journal."
- CEJ-D-26-67548, decision letter 2026-12-17: "it is being declined due to lack of sufficient novelty."

**چگونه اصلاح شود / how to fix:** Raise the product to maturity level 5 on real public data before Chemical Engineering Journal. Generic-methods digital-twin design manuscripts desk-reject even in scope.

**بررسی ماشینی / checks:** cej_novelty_priority_class, maturity_level_5, not_design_study_only

### PSG-018 — No duplicate live submission at the same journal

**عنوان:** ثبت تکراری در همان ژورنال ممنوع

**شدت / severity:** block

**حالت شکست / fail mode:** JCLEPRO-D-26-42982, Journal of Cleaner Production, 2026-12-17, Comments: "The duplicate submission (JCLEPRO-D-26-42794) is not allowed."

**شاهد لازم / required evidence:** `Live manuscripts: none` (or `different study:` when truthful) and `Other live manuscripts at this journal for this study: none`.

**منبع / sources:**

- JCLEPRO-D-26-42982, decision letter 2026-12-17: "The duplicate submission (JCLEPRO-D-26-42794) is not allowed."

**چگونه اصلاح شود / how to fix:** Withdraw the earlier manuscript at that journal before registering another copy of the same study.

**بررسی ماشینی / checks:** same_journal_duplicate_submission, dual_submission

### PSG-019 — IJMEDI sibling manuscripts must stay under 50% textual overlap

**عنوان:** شباهت متنی خواهر در IJMEDI باید زیر ۵۰٪ بماند

**شدت / severity:** block

**حالت شکست / fail mode:** IJMEDI-D-26-07827, 2026-12-16: "The article has over 50% of similarity with article #7809." IJMEDI-D-26-07809, 2026-12-16: "the article has over 50% of similarity with 2 articles submitted by the same author."

**شاهد لازم / required evidence:** `Textual overlap attestation: under 50%`, sibling ids listed, and a sibling distinctness note.

**منبع / sources:**

- IJMEDI-D-26-07827, decision letter 2026-12-16: "The article has over 50% of similarity with article #7809."
- IJMEDI-D-26-07809, decision letter 2026-12-16: "the article has over 50% of similarity with 2 articles submitted by the same author."

**چگونه اصلاح شود / how to fix:** Rewrite away from sibling IJMEDI manuscripts before another registration at that journal.

**بررسی ماشینی / checks:** ijmedi_sibling_similarity

### PSG-020 — IJMEDI rejects image/volumetrics scope and author-guide violations

**عنوان:** IJMEDI: Image خارج از scope و نقض راهنمای نویسندگان

**شدت / severity:** block

**حالت شکست / fail mode:** IJMEDI-D-26-07827, 2026-12-16: "Note that Image is out of scope." IJMEDI-D-26-07809, 2026-12-16: "the article does not adhere to the submission guidelines (abstract, word limit, summary table, one column format)." and "IJMEDI does not accept articles that are not in accordance with the submission guidelines."

**شاهد لازم / required evidence:** Imaging work needs an aims Quote that covers medical imaging. IJMEDI packs need the IJMEDI author-guide checklist lines.

**منبع / sources:**

- IJMEDI-D-26-07827, decision letter 2026-12-16: "Note that Image is out of scope."
- IJMEDI-D-26-07809, decision letter 2026-12-16: "IJMEDI does not accept articles that are not in accordance with the submission guidelines."

**چگونه اصلاح شود / how to fix:** Retarget MRI volumetrics to a medical-imaging journal. Fix abstract, summary table, and one-column format before IJMEDI.

**بررسی ماشینی / checks:** ijmedi_imaging_and_guidelines

### PSG-021 — Do not accept Elsevier transfer offers without named scope fit

**عنوان:** پذیرش کور transfer در Elsevier ممنوع

**شدت / severity:** block

**حالت شکست / fail mode:** POTE-D-26-01482, Polymer Testing, Mikael Hedenqvist, 2026-12-16: "it is not the right fit for our journal" with an Agree to Transfer link offered.

**شاهد لازم / required evidence:** `Elsevier transfer offer: none` or `declined` unless `Transfer target journal:` and a transfer-target aims Quote are recorded first.

**منبع / sources:**

- POTE-D-26-01482, decision letter 2026-12-16: "it is not the right fit for our journal."

**چگونه اصلاح شود / how to fix:** Choose a named no-APC journal whose aims quote fits the melt-index / process soft-sensor work. Do not click Agree to Transfer blindly.

**بررسی ماشینی / checks:** elsevier_transfer_scope_fit

### PSG-022 — European Cytokine Network is not the venue for computational protocol packs

**عنوان:** ECN جای بستهٔ پروتکل محاسباتی نیست

**شدت / severity:** block

**حالت شکست / fail mode:** Linda Qu, Managing Editor, European Cytokine Network, 2026-12-17, reply to the six-pack waiver request: "the manuscripts do not appear to align sufficiently with the journal's scope and current editorial priorities." and "we are unable to encourage their submission to ECN at this time."

**شاهد لازم / required evidence:** Aims Quote naming cytokine-network experimental scope when the manuscript is a computational pre-registration / protocol-locking pack.

**منبع / sources:**

- ECN editorial office, 2026-12-17: "the manuscripts do not appear to align sufficiently with the journal's scope and current editorial priorities."
- ECN editorial office, 2026-12-17: "we are unable to encourage their submission to ECN at this time."

**چگونه اصلاح شود / how to fix:** Retarget cytokine-family computational protocol manuscripts to journals whose scope matches the measured object. Do not submit to ECN on a protocol-pack template.

**بررسی ماشینی / checks:** ecn_computational_protocol_class

<!-- GATE-RULES:END -->

## Author preferences

- Author string, both forms, on the title page.
- Subscription or no-APC. Decline Open Choice.
- Maturity wording is "maturity level N".
- The agent stops at passwords, 2FA, ORCID OAuth, and payment.
