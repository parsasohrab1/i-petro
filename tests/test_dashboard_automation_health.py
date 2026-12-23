"""Regression tests for the dashboard automation-health banner."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_monitor_ok_status_is_rendered_as_healthy():
    html = (ROOT / "platform" / "index.html").read_text(encoding="utf-8")
    assert 'auto.overall==="healthy" || auto.overall==="ok"' in html
    assert 'const healthy=(auto.overall==="healthy" || auto.overall==="ok")&&!stale;' in html


def test_old_or_unavailable_snapshot_is_marked_stale():
    html = (ROOT / "platform" / "index.html").read_text(encoding="utf-8")
    assert 'const unavailable=auto.overall==="unavailable";' in html
    assert 'snapshotAgeHours>36' in html
    assert 'a.stale || unavailable || snapshotAgeHours>36' in html


def test_snapshot_age_is_visible_in_health_metrics():
    html = (ROOT / "platform" / "index.html").read_text(encoding="utf-8")
    assert '["سن گزارش (ساعت)",Number.isFinite(snapshotAgeHours)' in html
