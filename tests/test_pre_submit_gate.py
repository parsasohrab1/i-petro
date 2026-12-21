"""Pre-submit gate: living rules stay aligned, and a pack cannot pass while a known failure is still in it."""

import json
from pathlib import Path

from agent import pre_submit_gate as gate

AUTHOR = "Mohammad Parsa Sohrabi\nمحمد پارسا سهرابی\n"

JOURNAL = """Target journal: Example Networks
Revision of: none
Affiliation: Petro Pala Toos

## Aims and scope
Quote: "publishes empirical studies of computer and communication networks"
Source: https://journal.example/aims

## Why this paper fits
This empirical routing study reports measured delivery and cost on public topologies, which is the network-evaluation work the aims describe.

## APC
APC decision: subscription
Open Choice: decline
Payment before acceptance: no

## Prior rejections
- none

## Novelty versus prior work
Named prior work: Author et al., 2020, shortest-path routing only; Author et al., 2021, single-criterion failover
Delta: This manuscript adds a multi-criteria comparison against those baselines on the same public topologies.

## Maturity
Level: maturity level 5
Public data: Topology Zoo | https://example.test/topology | CC-BY | accessed 2026-12-16
Reproduce: `python run.py`
Results file: results.json
Baselines: shortest-path
Statistics: Wilcoxon signed-rank
Limits: This study does not show a field deployment or closed-loop control.

## Design framing
Framing: empirical

## Significance
Who acts: a network operator choosing a failover policy
Measured comparison: critical delivery versus the shortest-path baseline

## Claims
Attributions: Topology Zoo graphs and the cited routing baselines
Simulation or synthetic labelled: not applicable
"""

CHECKLIST = """## Dual submission
Live manuscripts: none
Design-study twin: none

## Same-journal siblings
Other live manuscripts at this journal for this study: none

## Elsevier transfer
Elsevier transfer offer: none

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
"""


def write_pack(root: Path, journal: str = JOURNAL, checklist: str = CHECKLIST, figure: bool = True) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "JOURNAL.md").write_text(journal, encoding="utf-8")
    (root / "CHECKLIST.md").write_text(checklist, encoding="utf-8")
    (root / "study-manuscript.md").write_text("Empirical manuscript.\n", encoding="utf-8")
    (root / "cover-letter.md").write_text("Cover letter.\n", encoding="utf-8")
    (root / "declaration.md").write_text("No competing interests.\n", encoding="utf-8")
    (root / "TITLE-PAGE-author-details.md").write_text(AUTHOR, encoding="utf-8")
    (root / "results.json").write_text(json.dumps({"baseline": {"shortest-path": 0.79}}), encoding="utf-8")
    if figure:
        (root / "fig1.png").write_bytes(b"\x89PNG\r\n")
    return root


def failed_ids(result: dict) -> set[str]:
    return {row["id"] for row in result["results"] if row["status"] == "FAIL"}


def test_lint_live_docs():
    assert gate.lint() == []


def test_complete_pack_passes_and_records_both_files(tmp_path: Path):
    pack = write_pack(tmp_path / "pack")
    result = gate.check_pack(pack)
    assert result["status"] == "PASS", result
    gate.record_result(pack, result)
    recorded = json.loads((pack / "PRE-SUBMIT-GATE.json").read_text(encoding="utf-8"))
    assert recorded["status"] == "PASS"
    checklist = (pack / "CHECKLIST.md").read_text(encoding="utf-8")
    assert "Pre-submit gate: PASS" in checklist
    gate.record_result(pack, result)
    assert checklist.count(gate.GATE_START) == 1 or (pack / "CHECKLIST.md").read_text(encoding="utf-8").count(gate.GATE_START) == 1


def test_comcom_resubmission_is_blocked(tmp_path: Path):
    journal = JOURNAL.replace("Target journal: Example Networks", "Target journal: Computer Communications")
    journal = journal.replace("Revision of: none", "Revision of: COMCOM-D-26-05668")
    journal = journal.replace(
        "- none",
        "- COMCOM-D-26-05668 | Computer Communications | novel contribution appears limited",
    )
    pack = write_pack(tmp_path / "pack", journal=journal)
    result = gate.check_pack(pack)
    assert "PSG-007" in failed_ids(result)
    text = " ".join(
        failure
        for row in result["results"]
        if row["id"] == "PSG-007"
        for failure in row["failures"]
    )
    assert "won't consider re-submission" in text


def test_scope_rejection_blocks_until_the_change_is_written(tmp_path: Path):
    journal = JOURNAL.replace(
        "Target journal: Example Networks",
        "Target journal: Geoenergy Science and Engineering",
    )
    journal = journal.replace("Revision of: none", "Revision of: GEOEN47720")
    journal = journal.replace(
        "- none",
        "- GEOEN47720 | Geoenergy Science and Engineering | topic falls outside of this journal's scope",
    )
    blocked = gate.check_pack(write_pack(tmp_path / "blocked", journal=journal))
    assert "PSG-001" in failed_ids(blocked)
    note = (
        "Scope change since rejection: yes\n"
        "Scope change note: The revised manuscript now studies geoenergy storage wells covered by the rebranded aims.\n"
    )
    allowed = journal.replace(
        "- GEOEN47720 | Geoenergy Science and Engineering | topic falls outside of this journal's scope",
        "- GEOEN47720 | Geoenergy Science and Engineering | topic falls outside of this journal's scope\n" + note,
    )
    opened = gate.check_pack(write_pack(tmp_path / "opened", journal=allowed))
    assert "PSG-001" not in failed_ids(opened)
    assert "PSG-007" not in failed_ids(opened)


def test_forbidden_maturity_label_and_gold_oa_and_live_twin(tmp_path: Path):
    labelled = write_pack(tmp_path / "labelled")
    token = "T" + "RL" + "4"
    journal = (labelled / "JOURNAL.md").read_text(encoding="utf-8") + f"\nNote: {token}\n"
    (labelled / "JOURNAL.md").write_text(journal, encoding="utf-8")
    assert "PSG-003" in failed_ids(gate.check_pack(labelled))

    paid = JOURNAL.replace("APC decision: subscription", "APC decision: gold-oa")
    assert "PSG-008" in failed_ids(gate.check_pack(write_pack(tmp_path / "paid", journal=paid)))

    checklist = CHECKLIST.replace("Design-study twin: none", "Design-study twin: GEOEN47946 still live")
    assert "PSG-010" in failed_ids(gate.check_pack(write_pack(tmp_path / "twin", checklist=checklist)))


def test_missing_figure_fails(tmp_path: Path):
    result = gate.check_pack(write_pack(tmp_path / "pack", figure=False))
    assert "PSG-005" in failed_ids(result)


def test_append_then_lint_and_reject_duplicate(tmp_path: Path):
    rules = tmp_path / "pre-submit-gate.json"
    checklist = tmp_path / "pre-submit-gate.md"
    rules.write_text(gate.RULES_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    checklist.write_text(gate.CHECKLIST_DOC.read_text(encoding="utf-8"), encoding="utf-8")
    payload = tmp_path / "rule.json"
    payload.write_text(
        json.dumps(
            {
                "rule": {
                    "id": "PSG-099",
                    "severity": "block",
                    "title": "Example appended rule",
                    "title_fa": "قاعدهٔ نمونه",
                    "fail_mode": "A letter said the topic was outside the journal.",
                    "how_to_fix": "Quote the aims before registering.",
                    "required_evidence": ["Aims and scope quote"],
                    "checks": ["aims_and_scope"],
                    "sources": [
                        {
                            "manuscript_id": "EXAMPLE-1",
                            "journal": "Example Journal",
                            "kind": "decision_letter",
                            "quote": "outside the journal",
                        }
                    ],
                }
            }
        ),
        encoding="utf-8",
    )
    assert gate.append_rule(payload, rules, checklist) == []
    assert gate.lint(rules, checklist) == []
    assert gate.append_rule(payload, rules, checklist)


def _retarget(journal_name: str, quote: str | None = None) -> str:
    journal = JOURNAL.replace("Target journal: Example Networks", f"Target journal: {journal_name}")
    if quote is not None:
        journal = journal.replace(
            'Quote: "publishes empirical studies of computer and communication networks"',
            f'Quote: "{quote}"',
        )
    return journal


def test_safety_science_blocks_delay_ops_and_ntsb_claims_until_the_quote_covers_them(tmp_path: Path):
    delay = write_pack(tmp_path / "delay", journal=_retarget("Safety Science"))
    (delay / "study-manuscript.md").write_text(
        "Operational flight-delay classification on full BTS on-time performance.\n",
        encoding="utf-8",
    )
    blocked = gate.check_pack(delay)
    assert "PSG-015" in failed_ids(blocked)
    generic = write_pack(
        tmp_path / "generic-safety",
        journal=_retarget("Safety Science", "publishes research on the safety of people"),
    )
    (generic / "study-manuscript.md").write_text(
        "Operational flight-delay classification on full BTS on-time performance.\n",
        encoding="utf-8",
    )
    assert "PSG-015" in failed_ids(gate.check_pack(generic))
    covered = write_pack(
        tmp_path / "delay-covered",
        journal=_retarget("Safety Science", "publishes studies of aviation operations and flight-delay risk"),
    )
    (covered / "study-manuscript.md").write_text(
        "Operational flight-delay classification on full BTS on-time performance.\n",
        encoding="utf-8",
    )
    assert "PSG-015" not in failed_ids(gate.check_pack(covered))

    ntsb = write_pack(tmp_path / "ntsb", journal=_retarget("Safety Science"))
    (ntsb / "study-manuscript.md").write_text(
        "What share of field values stated by a language model match the NTSB record.\n",
        encoding="utf-8",
    )
    ntsb_result = gate.check_pack(ntsb)
    assert "PSG-015" in failed_ids(ntsb_result)
    ntsb_text = " ".join(
        failure
        for row in ntsb_result["results"]
        if row["id"] == "PSG-015"
        for failure in row["failures"]
    )
    assert "does not fit within the scope of the journal" in ntsb_text
    ntsb_ok = write_pack(
        tmp_path / "ntsb-covered",
        journal=_retarget(
            "Safety Science",
            "publishes work on language-model claims checked against the NTSB record",
        ),
    )
    (ntsb_ok / "study-manuscript.md").write_text(
        "What share of field values stated by a language model match the NTSB record.\n",
        encoding="utf-8",
    )
    assert "PSG-015" not in failed_ids(gate.check_pack(ntsb_ok))

    other = write_pack(
        tmp_path / "chemical",
        journal=_retarget("Safety Science", "publishes research on industrial accident learning"),
    )
    (other / "study-manuscript.md").write_text(
        "Retrieval over public chemical-incident narratives for operator briefing.\n",
        encoding="utf-8",
    )
    assert "PSG-015" not in failed_ids(gate.check_pack(other))


def test_joim_blocks_non_integrative_manuscripts(tmp_path: Path):
    joim = _retarget("Journal of Integrative Medicine", "publishes research on integrative medicine")
    pgx = write_pack(tmp_path / "pgx", journal=joim)
    (pgx / "study-manuscript.md").write_text(
        "A pharmacogenomics decision aid for drug-gene pairs.\n",
        encoding="utf-8",
    )
    pgx_result = gate.check_pack(pgx)
    assert "PSG-016" in failed_ids(pgx_result)
    pgx_text = " ".join(
        failure
        for row in pgx_result["results"]
        if row["id"] == "PSG-016"
        for failure in row["failures"]
    )
    assert "not the most suitable outlet" in pgx_text
    assert "appropriateness of your manuscript" in pgx_text

    imaging = write_pack(tmp_path / "imaging", journal=joim)
    (imaging / "study-manuscript.md").write_text(
        "media imaging quality control for archived radiology files.\n",
        encoding="utf-8",
    )
    assert "PSG-016" in failed_ids(gate.check_pack(imaging))

    bare = write_pack(
        tmp_path / "bare",
        journal=_retarget("Journal of Integrative Medicine", "publishes clinical methods"),
    )
    (bare / "study-manuscript.md").write_text(
        "An herbal medicine and acupuncture study of integrative treatment.\n",
        encoding="utf-8",
    )
    assert "PSG-016" in failed_ids(gate.check_pack(bare))

    practice = write_pack(tmp_path / "practice", journal=joim)
    (practice / "study-manuscript.md").write_text(
        "An herbal medicine and acupuncture study of integrative treatment.\n",
        encoding="utf-8",
    )
    assert "PSG-016" not in failed_ids(gate.check_pack(practice))

    elsewhere = write_pack(tmp_path / "elsewhere")
    (elsewhere / "study-manuscript.md").write_text(
        "A pharmacogenomics decision aid for drug-gene pairs.\n",
        encoding="utf-8",
    )
    assert "PSG-016" not in failed_ids(gate.check_pack(elsewhere))


def test_cej_blocks_design_only_methanol_class(tmp_path: Path):
    cej = write_pack(tmp_path / "cej", journal=_retarget("Chemical Engineering Journal"))
    (cej / "study-manuscript.md").write_text(
        "A generic methods digital twin system for methanol reformer monitoring.\n",
        encoding="utf-8",
    )
    journal_text = cej.joinpath("JOURNAL.md").read_text(encoding="utf-8")
    journal_text = journal_text.replace("Level: maturity level 5", "Level: maturity level 3")
    cej.joinpath("JOURNAL.md").write_text(journal_text, encoding="utf-8")
    result = gate.check_pack(cej)
    assert "PSG-017" in failed_ids(result)


def test_cej_allows_empirical_m5_digital_twin_wording(tmp_path: Path):
    cej = write_pack(tmp_path / "cej-ok", journal=_retarget("Chemical Engineering Journal"))
    (cej / "study-manuscript.md").write_text(
        "This is not a design study. We benchmarked a digital twin system on measured public plant data.\n",
        encoding="utf-8",
    )
    assert "PSG-017" not in failed_ids(gate.check_pack(cej))


def test_same_journal_duplicate_blocks_live_sibling_id(tmp_path: Path):
    checklist = CHECKLIST.replace(
        "Live manuscripts: none",
        "Live manuscripts: JCLEPRO-D-26-42794",
    )
    pack = write_pack(tmp_path / "jcp", checklist=checklist)
    assert "PSG-018" in failed_ids(gate.check_pack(pack))


def test_ijmedi_allows_no_sibling_packs(tmp_path: Path):
    ijmedi = _retarget("International Journal of Medical Informatics", "publishes medical informatics")
    pack = write_pack(tmp_path / "ijmedi", journal=ijmedi)
    (pack / "study-manuscript.md").write_text(
        "Conformal risk stratification on a clinical cohort.\n",
        encoding="utf-8",
    )
    assert "PSG-019" not in failed_ids(gate.check_pack(pack))


def test_ijmedi_requires_sibling_rewrite_when_siblings_listed(tmp_path: Path):
    ijmedi = _retarget("International Journal of Medical Informatics", "publishes medical informatics")
    checklist = CHECKLIST.replace(
        "Same-journal sibling manuscript ids: none",
        "Same-journal sibling manuscript ids: IJMEDI-D-26-07809",
    )
    pack = write_pack(tmp_path / "ijmedi-sib", journal=ijmedi, checklist=checklist)
    assert "PSG-019" in failed_ids(gate.check_pack(pack))
    fixed = checklist.replace(
        "Textual overlap attestation: not applicable",
        "Textual overlap attestation: under 50%",
    ).replace(
        "Sibling manuscript ids reviewed: n/a",
        "Sibling manuscript ids reviewed: IJMEDI-D-26-07809; IJMEDI-D-26-07707",
    ).replace(
        "Sibling distinctness note: not applicable for non-IJMEDI packs",
        "Sibling distinctness note: Rewrote introduction, methods, and results tables so overlap with 07809 is under 50%.",
    )
    ok = write_pack(tmp_path / "ijmedi-ok", journal=ijmedi, checklist=fixed)
    assert "PSG-019" not in failed_ids(gate.check_pack(ok))


def test_ijmedi_blocks_mri_volumetrics_without_imaging_quote(tmp_path: Path):
    ijmedi = _retarget("International Journal of Medical Informatics", "publishes clinical decision support")
    pack = write_pack(tmp_path / "mri", journal=ijmedi)
    (pack / "study-manuscript.md").write_text(
        "MRI-derived brain volumetrics for dementia screening alerts.\n",
        encoding="utf-8",
    )
    assert "PSG-020" in failed_ids(gate.check_pack(pack))

    clinical_only = write_pack(
        tmp_path / "mri-clinical-quote",
        journal=_retarget("International Journal of Medical Informatics", "publishes clinical informatics"),
    )
    (clinical_only / "study-manuscript.md").write_text(
        "MRI-derived brain volumetrics for dementia screening alerts.\n",
        encoding="utf-8",
    )
    assert "PSG-020" in failed_ids(gate.check_pack(clinical_only))

    out_of_scope_quote = write_pack(
        tmp_path / "mri-bad-quote",
        journal=_retarget(
            "International Journal of Medical Informatics",
            "Note that Image is out of scope for this journal",
        ),
    )
    (out_of_scope_quote / "study-manuscript.md").write_text(
        "MRI-derived brain volumetrics for dementia screening alerts.\n",
        encoding="utf-8",
    )
    assert "PSG-020" in failed_ids(gate.check_pack(out_of_scope_quote))

    covered = write_pack(
        tmp_path / "mri-covered",
        journal=_retarget("International Journal of Medical Informatics", "publishes medical imaging informatics"),
    )
    (covered / "study-manuscript.md").write_text(
        "MRI-derived brain volumetrics for dementia screening alerts.\n",
        encoding="utf-8",
    )
    fixed_checklist = CHECKLIST.replace(
        "Textual overlap attestation: not applicable",
        "Textual overlap attestation: not applicable",
    )
    covered.joinpath("CHECKLIST.md").write_text(fixed_checklist, encoding="utf-8")
    assert "PSG-020" not in failed_ids(gate.check_pack(covered))


def test_blind_transfer_acceptance_fails_without_named_target(tmp_path: Path):
    checklist = CHECKLIST.replace("Elsevier transfer offer: none", "Elsevier transfer offer: accepted")
    pack = write_pack(tmp_path / "transfer", checklist=checklist)
    assert "PSG-021" in failed_ids(gate.check_pack(pack))

    source_only = write_pack(tmp_path / "transfer-source", checklist=checklist)
    journal_text = source_only.joinpath("JOURNAL.md").read_text(encoding="utf-8")
    journal_text += (
        "\nTransfer target journal: Journal of Process Control\n"
        'Transfer target aims quote: "publishes empirical process control studies"\n'
    )
    source_only.joinpath("JOURNAL.md").write_text(journal_text, encoding="utf-8")
    assert "PSG-021" in failed_ids(gate.check_pack(source_only))

    complete = write_pack(tmp_path / "transfer-ok", checklist=checklist)
    journal_text = complete.joinpath("JOURNAL.md").read_text(encoding="utf-8")
    journal_text += (
        "\nTransfer target journal: Journal of Process Control\n"
        'Transfer target aims quote: "publishes empirical process control and soft-sensor studies"\n'
        "Transfer target fit: This melt-index soft sensor reports hold-out PE plant benchmarks that match "
        "process-control scope at the transfer destination.\n"
    )
    complete.joinpath("JOURNAL.md").write_text(journal_text, encoding="utf-8")
    assert "PSG-021" not in failed_ids(gate.check_pack(complete))


def test_ecn_blocks_computational_protocol_pack(tmp_path: Path):
    ecn = _retarget("European Cytokine Network", "publishes clinical immunology reviews")
    pack = write_pack(tmp_path / "ecn", journal=ecn)
    (pack / "study-manuscript.md").write_text(
        "A computational framework for pre-registering cytokine perturbation assays before measurement.\n",
        encoding="utf-8",
    )
    assert "PSG-022" in failed_ids(gate.check_pack(pack))

    cytokine_only = write_pack(
        tmp_path / "ecn-cytokine-quote",
        journal=_retarget("European Cytokine Network", "publishes cytokine reviews"),
    )
    (cytokine_only / "study-manuscript.md").write_text(
        "A computational framework for pre-registering cytokine perturbation assays before measurement.\n",
        encoding="utf-8",
    )
    assert "PSG-022" in failed_ids(gate.check_pack(cytokine_only))

    covered = write_pack(
        tmp_path / "ecn-covered",
        journal=_retarget(
            "European Cytokine Network",
            "publishes experimental cytokine network assays and measurements",
        ),
    )
    (covered / "study-manuscript.md").write_text(
        "A computational framework for pre-registering cytokine perturbation assays before measurement.\n",
        encoding="utf-8",
    )
    assert "PSG-022" not in failed_ids(gate.check_pack(covered))


def test_cli_lint_and_check(tmp_path: Path):
    assert gate.main_cmd(["lint"]) == 0
    pack = write_pack(tmp_path / "pack")
    assert gate.main_cmd(["check", "--pack", str(pack)]) == 0
    recorded = json.loads((pack / "PRE-SUBMIT-GATE.json").read_text(encoding="utf-8"))
    assert recorded["status"] == "PASS"
