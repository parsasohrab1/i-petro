#!/usr/bin/env python3
"""Build a conservative, actionable review queue for every inventoried manuscript."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/manuscript_quality_gate_docx_inventory.json"
OUTPUT = ROOT / "data/manuscript_quality_gate_priority_queue.json"
ACTIONS = {
    "DISCUSSION_NOT_DETECTED": "Confirm whether a Discussion section exists under another heading; if absent, add an evidence-based discussion without introducing unsupported results.",
    "LIMITATIONS_NOT_DETECTED": "Confirm whether limitations are stated; if absent, document study-design, dataset, validation and external-validity limits that are actually applicable.",
    "RESULTS_NOT_DETECTED": "Determine whether completed empirical/simulation results exist. Separate achieved results from design targets and planned validation; never invent results.",
    "IN_TEXT_CITATIONS_NOT_DETECTED": "Manually map substantive claims to in-text citations and verify each source against its primary record.",
    "SAMPLE_SIZE_NOT_DETECTED": "Verify sample size, groups, controls, denominators and split strategy; if not applicable, explain the design rather than inventing n.",
    "NO_DOI_CANDIDATES": "Check bibliographic metadata and DOI availability for each reference; not every valid source has a DOI.",
    "NO_EMBEDDED_FIGURES": "Inspect the source folder and venue requirements; add figures only when they materially support the paper and can be traced to source data.",
    "NO_TABLES": "Review whether a structured methods/results table improves transparency; create one only from documented values.",
}

def main():
    inventory = json.loads(SOURCE.read_text(encoding="utf-8"))
    entries = []
    for item in inventory.get("entries", []):
        flags = item.get("review_flags") or []
        codes = [flag.get("code") for flag in flags if flag.get("code")]
        high = any(flag.get("severity") in {"major", "critical"} for flag in flags)
        entries.append({
            "manuscript_id": item.get("manuscript_id"),
            "title": item.get("title"),
            "venue": item.get("venue"),
            "source_file": item.get("manuscript_file"),
            "extracted_word_count": item.get("word_count_extracted"),
            "priority": "high" if high else "standard",
            "status": "pending_manual_review",
            "gate_outcome": "NOT_ASSESSED",
            "detected_flags": codes,
            "actions": [ACTIONS[code] for code in codes if code in ACTIONS],
            "source_signals": {
                "discussion_heading_detected": item.get("section_heading_signals", {}).get("discussion"),
                "limitations_heading_detected": item.get("section_heading_signals", {}).get("limitations"),
                "results_heading_detected": item.get("section_heading_signals", {}).get("results"),
                "sample_size_keyword_detected": item.get("content_presence_signals", {}).get("sample_size_signal"),
                "in_text_citation_pattern_count": item.get("author_year_citation_pattern_count"),
            },
        })
    entries.sort(key=lambda x: (x["priority"] != "high", x["manuscript_id"] or ""))
    queue = {
        "generated_at": datetime.now(timezone.utc).date().isoformat(),
        "source": "outputs/manuscript_quality_gate_docx_inventory.json",
        "purpose": "All-file structural review queue generated from DOCX extraction signals; not a scientific audit.",
        "scope_count": len(entries),
        "high_priority_count": sum(x["priority"] == "high" for x in entries),
        "default_gate_outcome": "NOT_ASSESSED",
        "entries": entries,
        "guardrails": [
            "Flags are automated structure/keyword candidates, not proof of missing content or scientific defects.",
            "No manuscript has been edited or approved by this queue.",
            "Do not overwrite originals; create revision copies after evidence review.",
            "No portal status or submission action is authorized.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Built review queue for {len(entries)} manuscript files; high priority: {queue['high_priority_count']}.")
    assert all(x["gate_outcome"] == "NOT_ASSESSED" for x in entries)

if __name__ == "__main__":
    main()
