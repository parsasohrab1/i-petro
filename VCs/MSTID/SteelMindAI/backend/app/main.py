from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sklearn.ensemble import IsolationForest

app = FastAPI(title="SteelMind AI API", version="0.1.0")

class TelemetryPoint(BaseModel):
    timestamp: datetime
    site_id: str
    asset_id: str
    sensor_id: str
    metric: str
    value: float
    unit: str
    quality_flag: str = "good"

class Alert(BaseModel):
    alert_id: str
    asset_id: str
    created_at: datetime
    severity: str
    anomaly_score: float
    explanation: list[str]
    status: str = "open"

TELEMETRY: dict[str, list[TelemetryPoint]] = {}
ALERTS: list[Alert] = []

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "steelmind-ai"}

@app.get("/api/v1/assets")
def assets() -> list[dict[str, Any]]:
    ids = sorted(TELEMETRY)
    return [{"asset_id": asset_id, "points": len(TELEMETRY[asset_id])} for asset_id in ids]

@app.post("/api/v1/telemetry")
def ingest(point: TelemetryPoint) -> dict[str, str]:
    if point.timestamp.tzinfo is None:
        raise HTTPException(422, "timestamp must include timezone")
    if point.quality_flag.lower() not in {"good", "uncertain", "bad"}:
        raise HTTPException(422, "quality_flag must be good, uncertain or bad")
    TELEMETRY.setdefault(point.asset_id, []).append(point)
    return {"status": "accepted", "asset_id": point.asset_id}

@app.post("/api/v1/analyze/{asset_id}")
def analyze(asset_id: str) -> dict[str, Any]:
    points = [p for p in TELEMETRY.get(asset_id, []) if p.quality_flag == "good"]
    if len(points) < 20:
        raise HTTPException(400, "at least 20 good-quality observations are required")
    values = np.array([[p.value] for p in points], dtype=float)
    model = IsolationForest(contamination="auto", random_state=42)
    model.fit(values)
    raw = model.decision_function(values)
    pred = model.predict(values)
    idx = int(np.argmin(raw))
    anomaly_score = float(-raw[idx])
    if pred[idx] == -1:
        alert = Alert(
            alert_id=str(uuid4()),
            asset_id=asset_id,
            created_at=datetime.now(timezone.utc),
            severity="medium",
            anomaly_score=anomaly_score,
            explanation=[f"Unusual {points[idx].metric} value relative to the submitted batch"],
        )
        ALERTS.append(alert)
        return {"asset_id": asset_id, "anomaly_detected": True, "alert": alert.model_dump(mode="json")}
    return {"asset_id": asset_id, "anomaly_detected": False, "note": "No anomaly flagged by the baseline model"}

@app.get("/api/v1/alerts")
def list_alerts() -> list[dict[str, Any]]:
    return [a.model_dump(mode="json") for a in ALERTS]

@app.patch("/api/v1/alerts/{alert_id}/acknowledge")
def acknowledge(alert_id: str) -> dict[str, str]:
    for alert in ALERTS:
        if alert.alert_id == alert_id:
            alert.status = "acknowledged"
            return {"status": "acknowledged", "alert_id": alert_id}
    raise HTTPException(404, "alert not found")
