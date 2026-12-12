import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_seed_contains_iran_ai_events_with_sources_and_dates():
    payload = json.loads((ROOT / "events_seed.json").read_text(encoding="utf-8"))
    iran = [e for e in payload["events"] if e.get("region") == "iran"]
    assert len(iran) >= 15
    assert all(e.get("date_fa") for e in iran)
    assert all(e.get("date_status") in {"confirmed", "to_verify", "tba"} for e in iran)
    assert all(e.get("source") for e in iran)


def test_iran_events_from_1405_are_kept_visible_after_completion():
    from agent.events import dashboard_visible

    completed = {
        "region": "iran",
        "date_fa": "۱۸ و ۱۹ آذر ۱۴۰۵ – شیراز",
        "end": "2026-12-10",
    }
    assert dashboard_visible(completed)


def test_non_iran_past_event_is_not_kept_by_iran_calendar_rule():
    from agent.events import dashboard_visible

    completed_world = {
        "region": "world",
        "date_fa": "",
        "end": "2020-01-01",
    }
    assert not dashboard_visible(completed_world)
