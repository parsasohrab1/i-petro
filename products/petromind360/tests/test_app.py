from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_module_inventory():
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["product"] == "PetroMind 360"
    modules = client.get("/api/modules").json()
    assert modules["count"] == 9


def test_water_summary_is_explicitly_demo():
    response = client.get("/api/water/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "synthetic_demo"
    assert payload["balance"]["intake_m3_h"] > 0


def test_plan_respects_feed_and_capacity_constraints():
    response = client.post("/api/plan/recommendation", json={
        "feed_available": 80, "demand_a": 60, "demand_b": 60,
        "capacity_a": 45, "capacity_b": 45, "maintenance_loss": 10
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["checks"]["feed_constraint_ok"]
    assert payload["checks"]["capacity_a_ok"]
    assert payload["checks"]["capacity_b_ok"]
    assert payload["recommended"]["total"] <= 70


def test_security_events_and_executive_dashboard():
    events = client.get("/api/security/events")
    assert events.status_code == 200
    assert events.json()["connection"] == "isolated_no_live_ot_connection"
    page = client.get("/executive")
    root = client.get("/")
    assert root.status_code == 200
    assert "مرکز فرماندهی هوشمند" in root.text
    assert page.status_code == 200
    assert "PetroMind 360" in page.text
    assert "synthetic data" in page.text
