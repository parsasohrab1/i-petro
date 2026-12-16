# Software Requirements Specification — SteelMind AI

## 1. Scope
A web-based, read-only industrial AI platform for asset health monitoring and predictive-maintenance decision support in steel plants.

## 2. Functional requirements
- FR-01: Import time-series telemetry from CSV initially; historian adapters are pluggable.
- FR-02: Validate timestamp, units, missingness, duplicate records and sensor ranges.
- FR-03: Maintain sites, areas, assets, sensors and criticality metadata.
- FR-04: Calculate rolling statistical features and baseline anomaly scores.
- FR-05: Return explainable alert records with asset, timestamp, severity, score and contributing features.
- FR-06: Support alert acknowledgement, comments and status transitions.
- FR-07: Export alerts and asset health summaries to CSV/JSON.
- FR-08: Record user actions and model versions in an audit log.
- FR-09: Provide role-based access for admin, reliability engineer and viewer.
- FR-10: Display RUL only for assets/models that pass a documented data-sufficiency gate.

## 3. Non-functional requirements
- NFR-01: Read-only by design; no control commands or PLC write API.
- NFR-02: All timestamps stored in UTC and displayed in site timezone.
- NFR-03: API authentication required outside local development.
- NFR-04: Secrets supplied through environment variables, never committed.
- NFR-05: Inference and ingestion logs must be traceable.
- NFR-06: Support on-premise deployment for OT network constraints.
- NFR-07: Degraded operation must be explicit when telemetry is stale or incomplete.

## 4. Initial data schema
Required fields: timestamp, site_id, asset_id, sensor_id, metric, value, unit, quality_flag, source_id. Optional contextual fields: speed_rpm, load_pct, operating_mode, ambient_temp_c, maintenance_event_id.

## 5. API (initial)
- GET /health
- GET /api/v1/assets
- POST /api/v1/telemetry
- POST /api/v1/analyze/{asset_id}
- GET /api/v1/alerts
- PATCH /api/v1/alerts/{alert_id}/acknowledge

## 6. Security
Use OAuth2/OIDC integration in production, RBAC, TLS, encrypted backups, audit logs, least-privilege service accounts and network segmentation. The starter local mode is not production-secure until identity provider integration and deployment hardening are completed.

## 7. Validation
Unit tests, API tests, data-quality tests, time-based holdout validation, asset-wise holdout where appropriate, expert review and shadow-mode pilot. Avoid random row splitting that leaks adjacent time-series observations between train and test.
