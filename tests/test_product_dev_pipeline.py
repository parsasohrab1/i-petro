"""Product Development pipeline seed + dashboard wiring."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "platform" / "index.html").read_text(encoding="utf-8")
SEED = json.loads((ROOT / "platform" / "product_dev_seed.json").read_text(encoding="utf-8"))
PRODUCTS = json.loads((ROOT / "platform" / "products_seed.json").read_text(encoding="utf-8"))


EXPECTED_STAGES = [
    "select",
    "tech",
    "desirability",
    "optimize",
    "pilot",
    "sales",
    "funding",
]

WAVE1 = {"sogf_dof", "idrill", "gas_turbine", "neuropredict"}


def test_product_dev_stages_order():
    ids = [s["id"] for s in SEED["stages"]]
    assert ids == EXPECTED_STAGES


def test_pipeline_seeded_for_every_catalogue_product():
    product_ids = {p["id"] for p in PRODUCTS["products"]}
    pipe_ids = set(SEED["pipelines"])
    assert product_ids <= pipe_ids
    for pid in product_ids:
        rec = SEED["pipelines"][pid]
        assert rec["product_id"] == pid
        assert rec["stage"] in EXPECTED_STAGES
        assert set(rec["progress"]) == set(EXPECTED_STAGES)
        assert rec["trl_checklist"], pid


def test_wave1_products_in_catalogue():
    by_id = {p["id"]: p for p in PRODUCTS["products"]}
    for pid in WAVE1:
        assert pid in by_id, f"missing wave-1 product {pid}"
        assert by_id[pid].get("wave") == 1


def test_neuropredict_partners_are_from_published_map_only():
    partners = SEED["pipelines"]["neuropredict"]["partners"]
    assert len(partners) >= 3
    names = {p["name"] for p in partners}
    assert "Maryam Noroozian, MD" in names
    for p in partners:
        assert p.get("linkedin") is not None
        assert "auto" not in (p.get("notes") or "").lower() or "Do not auto" in (p.get("notes") or "")


def test_dashboard_has_dev_subtab_and_view():
    assert '["dev","توسعه محصول"]' in HTML
    assert 'VIEWS["basket.dev"]' in HTML
    assert "handleProdDevAct" in HTML
    assert "product_dev" in HTML
    assert "canEditProdDev" in HTML
    assert "canAssignOthers()?(v.assignee||S.me.id):S.me.id" in HTML
    assert "safeUrl" in HTML
    assert "esc(faDate(t.due))" in HTML
    # basAcc-only users stay on list/data — not the maturity board
    assert 'basAcc()&&!["list","data"].includes(k)' in HTML
    assert 'basAcc()&&!["list","data","dev"].includes(k)' not in HTML


def test_email_templates_are_manual_only():
    for rec in SEED["pipelines"].values():
        fa = (rec.get("email_templates") or {}).get("fa", "")
        en = (rec.get("email_templates") or {}).get("en", "")
        assert "پایلوت" in fa or "pilot" in en.lower()
        assert "Subject:" in en or "Dear" in en
