"""Conservative, read-only first-pass scan for manuscript quality-gate candidates.

This script flags missing/possibly inconsistent evidence. It does not certify truth,
recompute scientific results, verify references against the web, or modify manuscripts.
"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
CRITERIA = {
    "NUM-01": "Cross-section numeric reconciliation requires source data and human review.",
    "REF-01": "Reference existence and claim support require primary-source verification.",
    "FIG-01": "Figure/table readability, units and data alignment require asset review.",
    "MET-01": "Methods must document design, sample, groups/controls, splits and assumptions.",
    "DAT-01": "Every dataset must have a provenance and real/synthetic/simulation classification.",
    "CLM-01": "Claims and conclusions require human evidence calibration.",
    "REP-01": "Reproduction requires code, environment, seed and rerun evidence.",
    "NOV-01": "Novelty requires comparison with closest prior work.",
    "ETH-01": "Ethics, funding, conflicts and authorship require author confirmation.",
    "SUB-01": "Scope, current instructions, exclusivity and red-list status require review.",
}

def extract_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    paragraphs = []
    for p in root.iter(W_NS + "p"):
        text = "".join((node.text or "") for node in p.iter(W_NS + "t"))
        if text.strip():
            paragraphs.append(text)
    return "\n".join(paragraphs)

def scan(path: Path) -> dict:
    try:
        text = extract_docx(path)
    except Exception as exc:
        return {"file": str(path), "outcome": "NOT_ASSESSED",
                "error": f"Unable to extract DOCX: {type(exc).__name__}: {exc}",
                "criteria": {key: "NOT_ASSESSED" for key in CRITERIA}}
    lower = text.lower()
    presence = {
        "methods_heading": bool(re.search(r"(?im)^\s*(methods?|materials and methods|methodology)\b", text)),
        "results_heading": bool(re.search(r"(?im)^\s*results?\b", text)),
        "discussion_or_conclusion": bool(re.search(r"(?im)^\s*(discussion|conclusions?)\b", text)),
        "limitations_term": "limitation" in lower,
        "sample_size_term": bool(re.search(r"\b(sample size|n\s*=|participants|observations|records)\b", lower)),
        "data_source_term": bool(re.search(r"\b(data source|dataset|data set|repository)\b", lower)),
        "references_heading": bool(re.search(r"(?im)^\s*(references|bibliography)\b", text)),
        "ethics_term": bool(re.search(r"\b(ethics|irb|consent|ethical approval)\b", lower)),
    }
    # Presence checks are only navigation hints; they never mark a scientific criterion as passed.
    return {
        "file": str(path),
        "sha256": __import__("hashlib").sha256(path.read_bytes()).hexdigest(),
        "word_count_approx": len(re.findall(r"\b\w+\b", text)),
        "outcome": "NOT_ASSESSED",
        "presence_hints": presence,
        "criteria": {key: "NOT_ASSESSED" for key in CRITERIA},
        "required_human_checks": list(CRITERIA.values()),
        "warning": "Presence of a heading or keyword is not evidence that the underlying claim is valid.",
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="DOCX file or directory to scan")
    parser.add_argument("--output", type=Path, default=Path("manuscript_quality_gate_report.json"))
    args = parser.parse_args()
    files = [args.path] if args.path.is_file() else sorted(args.path.rglob("*.docx"))
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "policy": "data/manuscript_quality_gate_policy.json",
        "scope_count": len(files),
        "notice": "First-pass inventory only. All scientific criteria remain NOT_ASSESSED until evidence review.",
        "items": [scan(path) for path in files],
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Scanned {len(files)} DOCX file(s); all criteria remain NOT_ASSESSED pending evidence review.")
    print(f"Report: {args.output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
