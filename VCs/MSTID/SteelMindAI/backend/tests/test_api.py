from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_rejects_timezone_naive_timestamp():
    response = client.post("/api/v1/telemetry", json={
        "timestamp": "2026-01-01T10:00:00",
        "site_id": "SYNTHETIC-SITE",
        "asset_id": "SYNTHETIC-PUMP-01",
        "sensor_id": "SYNTHETIC-VIB-01",
        "metric": "vibration_rms",
        "value": 1.2,
        "unit": "mm/s",
        "quality_flag": "good"
    })
    assert response.status_code == 422
