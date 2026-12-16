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
                    "id": "PSG-015",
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


def test_cli_lint_and_check(tmp_path: Path):
    assert gate.main_cmd(["lint"]) == 0
    pack = write_pack(tmp_path / "pack")
    assert gate.main_cmd(["check", "--pack", str(pack)]) == 0
    recorded = json.loads((pack / "PRE-SUBMIT-GATE.json").read_text(encoding="utf-8"))
    assert recorded["status"] == "PASS"
