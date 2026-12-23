#!/usr/bin/env python3
"""Build a read-only structural inventory of registered manuscript DOCX files.

This is not a scientific review. It does not validate facts, references, data,
figures or conclusions. Every manuscript remains NOT_ASSESSED.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/articles_export/article_registry.json"
OUTPUT = ROOT / "outputs/manuscript_quality_gate_docx_inventory.json"

SIGNALS = {
    "abstract": r"^abstract$",
    "introduction": r"^\d*\.?\s*introduction$",
    "methods": r"^(?:\d+\.?\s*)?(?:methods?|materials and methods|methodology|study design|experimental setup|system requirements|system architecture|decision system architecture|simulation protocol.*|.*methods.*|.*model.*|.*implementation.*|.*optimization.*|.*architecture.*|.*design.*)$",
    "results": r"^(?:\d+\.?\s*)?results?(?: and discussion)?(?:\s*[:–-].*)?$",
    "discussion": r"^(?:\d+\.?\s*)?discussion(?:\s+and\s+limitations)?$",
    "conclusion": r"^(?:\d+\.?\s*)?conclusions?$",
    "limitations": r"^(?:\d+\.?\s*)?limitations?$|^(?:\d+\.?\s*)?discussion\s+and\s+limitations$",
    "references": r"^(?:references|bibliography)$",
}
PLACEHOLDER = re.compile(
    r"\[(?:insert|add|author|date|journal|reference|citation|figure|table|sample|n=|xx|tbd)[^\]]*\]"
    r"|\b(?:TODO|TBD|INSERT\s+HERE|PLACEHOLDER)\b", re.I
)
NUMBER = re.compile(r"(?<![A-Za-z])[-+]?\d+(?:[.,]\d+)?%?(?![A-Za-z])")

def extract_docx(path: Path):
    doc = Document(str(path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    table_text = []
    for table in doc.tables:
        for row in table.rows:
            table_text.extend(cell.text.strip() for cell in row.cells if cell.text.strip())
    text = "\n".join(paragraphs + table_text)
    headings = [p.text.strip() for p in doc.paragraphs
                if p.style and p.style.name.lower().startswith("heading") and p.text.strip()]
    if not headings:
        headings = [p for p in paragraphs if re.match(
            r"^(?:abstract|\d+(?:\.\d+)*\s+[A-Z]|introduction|methods?|results?|discussion|conclusions?|references|bibliography)\b",
            p, re.I)]
    lower = text.lower()
    signals = {
        "sample_size_signal": bool(re.search(
            r"\bn\s*=\s*\d+|\b\d[\d,]*\s+(?:patients|records|wells|rivers|images|samples|observations|participants)\b",
            lower)),
        "data_provenance_signal": bool(re.search(
            r"dataset|data source|zenodo|usgs|nasa|petrobras|simulat|synthetic|real-world|observed data",
            lower)),
        "validation_signal": bool(re.search(
            r"validation|test set|hold.?out|cross.?validation|external validation", lower)),
        "uncertainty_signal": bool(re.search(
            r"confidence interval|bootstrap|conformal|uncertainty|standard error", lower)),
        "reproducibility_signal": bool(re.search(
            r"github|code availability|random seed|software version|reproducib", lower)),
        "ethics_signal": bool(re.search(
            r"ethics|irb|consent|ethical approval|institutional review", lower)),
        "funding_signal": bool(re.search(r"funding|financial support|grant", lower)),
        "conflict_signal": bool(re.search(
            r"competing interests|conflict of interest|declaration of interest", lower)),
    }
    headings_found = {}
    normalized = [re.sub(r"\s+", " ", h).strip().lower() for h in headings]
    for key, pattern in SIGNALS.items():
        headings_found[key] = any(re.search(pattern, h, re.I) for h in normalized)
    placeholders = sorted(set(m.group(0) for m in PLACEHOLDER.finditer(text)))
    numeric_evidence = []
    current_section = "front_matter"
    for index, paragraph in enumerate(doc.paragraphs):
        value = paragraph.text.strip()
        if not value:
            continue
        style = paragraph.style.name.lower() if paragraph.style else ""
        if style.startswith("heading"):
            current_section = value[:160]
            continue
        numbers = NUMBER.findall(value)
        if numbers:
            numeric_evidence.append({
                "paragraph_index": index,
                "section_candidate": current_section,
                "numbers": numbers[:20],
                "text_excerpt": value[:320],
            })
    dois = sorted(set(re.findall(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", text, re.I)))
    urls = sorted(set(re.findall(r"https?://[^\s)\]>]+", text, re.I)))
    author_year_citations = re.findall(
        r"\([A-Z][A-Za-z-]+(?:\s+et al\.)?,?\s*(?:19|20)\d{2}[a-z]?\)", text
    )
    reference_paragraphs = []
    main_text_paragraphs = []
    in_references = False
    for paragraph in doc.paragraphs:
        value = paragraph.text.strip()
        if not value:
            continue
        if re.fullmatch(r"(?:references|bibliography)", value, re.I):
            in_references = True
            continue
        if in_references and paragraph.style and paragraph.style.name.lower().startswith("heading"):
            break
        if in_references:
            reference_paragraphs.append(value)
        else:
            main_text_paragraphs.append(value)
    reference_text = "\n".join(reference_paragraphs)
    reference_entries = [part.strip() for part in re.split(r"(?m)(?=^\s*\[\d+\])", reference_text) if part.strip()]
    if len(reference_entries) <= 1:
        reference_entries = reference_paragraphs
    in_text_numeric_citations = re.findall(r"\[\d+(?:\s*[-,]\s*\d+)*\]", "\n".join(main_text_paragraphs))
    return {
        "paragraph_count": len(paragraphs),
        "word_count_extracted": len(re.findall(r"\b\w+\b", text)),
        "table_count": len(doc.tables),
        "inline_image_count": len(doc.inline_shapes),
        "heading_candidates": headings[:80],
        "section_heading_signals": headings_found,
        "content_presence_signals": signals,
        "placeholder_candidate_count": len(PLACEHOLDER.findall(text)),
        "placeholder_candidates": placeholders[:30],
        "numeric_token_count": len(NUMBER.findall(text)),
        "numeric_token_samples": NUMBER.findall(text)[:40],
        "numeric_evidence_candidates": numeric_evidence[:100],
        "doi_candidates_unverified": dois,
        "url_candidates_unverified": urls[:100],
        "author_year_citation_pattern_count": len(author_year_citations),
        "reference_entry_candidate_count": len(reference_entries),
        "reference_entry_samples_unverified": reference_entries[:12],
        "in_text_numeric_citation_candidate_count": len(in_text_numeric_citations),
    }

def main():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    manuscripts = [r for r in registry.get("list", []) if r.get("status_key") == "ms" or (r.get("status_key") == "pack_ready" and r.get("manuscript_file"))]
    entries = []
    for row in manuscripts:
        rel = row.get("manuscript_file") or ""
        path = ROOT / rel
        base = {
            "manuscript_id": row.get("id"),
            "title": row.get("title"),
            "venue": row.get("venue"),
            "manuscript_file": rel,
            "registry_word_count": row.get("manuscript_words"),
            "registry_status_key": row.get("status_key"),
            "editorial_status": row.get("status"),
            "registration_status": row.get("registration_status"),
            "gate_outcome": "NOT_ASSESSED",
        }
        if not path.is_file():
            base.update({"file_exists": False, "extraction_error": "Registered DOCX path not found"})
        else:
            try:
                base.update({"file_exists": True, **extract_docx(path)})
            except Exception as exc:
                base.update({"file_exists": True, "extraction_error": f"{type(exc).__name__}: {exc}"})
        flags = []
        sections = base.get("section_heading_signals", {})
        if not sections.get("discussion"):
            flags.append({"code": "DISCUSSION_NOT_DETECTED", "severity": "major", "note": "No Discussion heading detected; author review required."})
        if not sections.get("limitations"):
            flags.append({"code": "LIMITATIONS_NOT_DETECTED", "severity": "major", "note": "No explicit limitations heading detected; author review required."})
        if not sections.get("results"):
            flags.append({"code": "RESULTS_NOT_DETECTED", "severity": "major", "note": "No Results heading detected; distinguish results from design targets and planned validation."})
        if not base.get("author_year_citation_pattern_count") and not base.get("in_text_numeric_citation_candidate_count"):
            flags.append({"code": "IN_TEXT_CITATIONS_NOT_DETECTED", "severity": "major", "note": "No recognizable in-text citation markers detected; manually link references to claims."})
        if not base.get("sample_size_signal", base.get("content_presence_signals", {}).get("sample_size_signal", False)):
            flags.append({"code": "SAMPLE_SIZE_NOT_DETECTED", "severity": "review", "note": "Sample size/denominator not detected by keyword scan; confirm n, groups, controls or justify design-only study."})
        if not base.get("doi_candidates_unverified"):
            flags.append({"code": "NO_DOI_CANDIDATES", "severity": "review", "note": "No DOI string detected; verify reference metadata and DOI availability manually. Not every source requires a DOI."})
        if not base.get("inline_image_count"):
            flags.append({"code": "NO_EMBEDDED_FIGURES", "severity": "review", "note": "No embedded figure image detected; confirm journal requirements and whether evidence plots are needed."})
        if base.get("table_count") == 0:
            flags.append({"code": "NO_TABLES", "severity": "review", "note": "No table detected; confirm whether a structured results/data table would improve transparency."})
        base["review_flags"] = flags
        entries.append(base)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "report_type": "read_only_docx_structural_inventory_not_scientific_audit",
        "source_registry": "data/articles_export/article_registry.json",
        "registered_manuscript_count": len(manuscripts),
        "scope_note": "Includes status_key=ms plus pack_ready records that have a manuscript DOCX path. Abstract-only pack_ready records are excluded.",
        "docx_file_count": sum(bool(x.get("file_exists")) for x in entries),
        "extraction_success_count": sum("word_count_extracted" in x for x in entries),
        "extraction_error_count": sum("extraction_error" in x for x in entries),
        "default_gate_outcome": "NOT_ASSESSED",
        "limitations": [
            "Heading and keyword presence are navigation hints, not proof of scientific adequacy.",
            "No numeric reconciliation against raw data was performed.",
            "No reference, DOI or claim-support verification was performed.",
            "No visual inspection of embedded figures was performed.",
            "No code, source dataset or model was executed.",
            "No ethics, consent, funding, conflict or authorship declaration was independently confirmed.",
            "No manuscript was edited or overwritten."
        ],
        "entries": entries,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Registered manuscripts: {len(manuscripts)}")
    print(f"DOCX present: {report['docx_file_count']}; extracted: {report['extraction_success_count']}; errors: {report['extraction_error_count']}")
    print("All gate outcomes remain NOT_ASSESSED.")
    if report["extraction_error_count"]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
