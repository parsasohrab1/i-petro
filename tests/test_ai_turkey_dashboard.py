import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_ai_in_turkey_data_has_all_market_sections():
    data = json.loads((ROOT / "data" / "ai_in_turkey.json").read_text(encoding="utf-8"))
    assert data["market"] == "Türkiye"
    assert data["events"] and data["investors"] and data["projects"] and data["programs"]
    assert data["sources"]


def test_ai_in_turkey_is_integrated_into_main_dashboard():
    html = (ROOT / "platform" / "index.html").read_text(encoding="utf-8")
    assert '["turkey","AI in Turkey · Türkiye"]' in html
    assert 'VIEWS["market.turkey"]' in html
    assert 'data/ai_in_turkey.json' in html
