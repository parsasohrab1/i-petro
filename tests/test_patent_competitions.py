import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "patent_competitions_seed.json"


def test_competition_catalog_has_unique_ids_and_sources():
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    rows = payload["competitions"]
    ids = [row["id"] for row in rows]
    assert len(rows) >= 20
    assert len(ids) == len(set(ids))
    assert all(row.get("url") and row.get("source") for row in rows)
    assert all(row.get("patent_requirement") and row.get("patent_requirement_fa") for row in rows)


def test_geneva_and_iena_ip_eligibility_are_not_conflated():
    rows = {row["id"]: row for row in json.loads(DATA.read_text(encoding="utf-8"))["competitions"]}
    assert rows["geneva-2027"]["patent_requirement"] == "required"
    assert rows["geneva-2027"]["deadline"] == "2027-02-22"
    assert rows["iena-2027"]["patent_requirement"] == "not_required_as_general_entry_condition"
    assert rows["iena-2027"]["prototype"] == "yes"


def test_unannounced_dates_are_not_fabricated():
    rows = json.loads(DATA.read_text(encoding="utf-8"))["competitions"]
    assert all(row["start"] and row["end"] for row in rows if row["date_status"] == "confirmed")
    assert all(not row["start"] and not row["end"] for row in rows if row["date_status"] == "tba")
