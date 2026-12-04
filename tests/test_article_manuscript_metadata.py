import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENERGY = {
    "s_eg", "s_pet", "s_jpse", "s_iai", "s_iqicsa", "s_mimar",
    "s_front_nuc", "s_icqe", "s_ps", "applied_energy_elsevier",
    "global_energy_show_2027", "eign_2027_gas", "p_ccus", "p_spe"
}
MEDICAL = {
    "s_iqim", "s_icmhi", "s_aimh", "s_jimg", "s_cmi", "s_mie", "s_npj",
    "p_gs", "p_aimed", "p_ioch", "p_healthinfo", "p_isct"
}
OTHER = {"s_qip", "s_isie", "s_hydro", "s_quantics", "intellisys_2027_ml"}


def load_map(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))["map"]


def author_line(manuscript):
    return next(
        b["x"] for b in manuscript["blocks"]
        if b.get("t") == "p" and "Mohammad Parsa Sohrabi" in b.get("x", "")
    )


def test_domain_affiliations_are_consistent_in_both_manuscript_sources():
    paths = [
        "outputs/manuscripts/manuscripts.json",
        "outputs/dashboard_data/article_manuscripts.json",
    ]
    for path in paths:
        manuscripts = load_map(path)
        for article_id in ENERGY & manuscripts.keys():
            line = author_line(manuscripts[article_id])
            assert "Petro Pala Toos, Tehran, Iran" in line
            assert "Parsa International Group" not in line
        for article_id in MEDICAL & manuscripts.keys():
            line = author_line(manuscripts[article_id])
            assert "Parsa International Group, Istanbul, Türkiye" in line
            assert "Petro Pala Toos" not in line
        for article_id in OTHER & manuscripts.keys():
            line = author_line(manuscripts[article_id])
            assert "Petro Pala Toos" not in line
            assert "Parsa International Group" not in line


def test_structured_manuscripts_have_no_internal_draft_or_agent_notes():
    manuscripts = load_map("outputs/manuscripts/manuscripts.json")
    for article in manuscripts.values():
        text = "\n".join(str(b.get("x", "")) for b in article["blocks"])
        assert "DRAFT. System at" not in text
        assert "Submitting team member:" not in text
        assert "well well log" not in text.lower()
        assert "As an AI language model" not in text


def test_artifact_manuscripts_use_the_correct_author_identity():
    drafts = json.loads((ROOT / "data/article_drafts.json").read_text(encoding="utf-8"))["drafts"]
    assert len(drafts) == 4
    assert all(d["submitting_team_member"] == "Mohammad Parsa Sohrabi" for d in drafts.values())


def test_manuscript_builder_does_not_hardcode_one_affiliation_for_all_papers():
    source = (ROOT / "scripts/build_article_word_files.py").read_text(encoding="utf-8")
    assert "def affiliation_for(article_id):" in source
    assert "affiliation = affiliation_for(row[\"id\"])" in source
    assert "registry sheet" in source.lower() or "submission-style manuscript" in source.lower()
