# SteelMind AI — Steel Industry Predictive Maintenance

**Product owner:** PetroPalaToos  
**Target investor / industrial partner:** MSTID Fund (Mobarakeh Steel Technology and Innovation Development)  
**Product class:** Industrial AI / Industry 4.0 / rotating-asset reliability  
**Target maturity:** TRL 5, conditional on validation with representative steel-plant data and an industrially relevant test environment.

## Product proposition
SteelMind AI is a read-only, explainable condition-monitoring and predictive-maintenance platform for critical steel-plant rotating assets. Initial scope: motors, pumps, fans, compressors, gearboxes, bearings and rolling-mill auxiliary drives.

It combines historian/SCADA telemetry, vibration and temperature signals, electrical measurements, operating context and maintenance work orders to detect abnormal behaviour, rank asset risk, estimate remaining useful life (RUL) where data supports it, and create actionable maintenance recommendations for human approval.

## Why MSTID
MSTID is the venture and innovation arm associated with Mobarakeh Steel. Public material shows activity around steel-sector Industry 4.0, AI/ML, industrial IoT, energy optimisation, supply-chain resilience and industrial robotics/cobots. SteelMind targets the reliability/AI/IoT intersection and should be pitched against a named steel-plant asset problem, not as generic AI software.

## MVP boundary
- Read-only data ingestion; no PLC/DCS write access.
- Asset registry and sensor/point mapping.
- Data-quality checks and historian replay.
- Baseline anomaly detection with explainable features.
- Risk scoring and alert acknowledgement.
- Maintenance event/work-order linkage.
- Model monitoring, audit trail and role-based access.

RUL is a later capability and will be shown only when sufficient run-to-failure or degradation history exists. The MVP must not invent precise failure dates from sparse data.

## TRL 5 evidence gate
TRL 5 is not claimed merely because a dashboard or synthetic demo works. It requires:
1. A representative steel-plant use case and documented operational context.
2. Real or partner-approved representative telemetry with provenance and quality checks.
3. Validation in a relevant industrial test environment or shadow-mode pilot.
4. Comparison against maintenance-expert labels / known events and baseline methods.
5. Measured precision/recall, false-alarm rate, lead time, data availability and model drift.
6. Cybersecurity, access-control, audit and deployment evidence.

Until these gates are met, status is **development target / TRL 3–4**, not verified TRL 5.

## Repository staging note
This project is currently staged under `i-petro/VCs/MSTID/SteelMindAI` because the connected GitHub integration in this session does not expose a create-new-repository operation. Once a dedicated repository is created, this folder can be migrated without changing the product architecture.

## Structure
- `docs/BRS.md` — business requirements
- `docs/SRS.md` — software requirements
- `docs/ARCHITECTURE.md` — system design and deployment
- `docs/TRL5_VALIDATION.md` — evidence plan
- `backend/` — FastAPI service skeleton
- `frontend/` — React dashboard starter
- `infra/` — local development stack
- `tests/` — initial API tests

## Local development
Requires Python 3.11+ and Node.js 20+.

Backend:
```bash
cd backend
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

All initial demo data must be labelled synthetic. Never present synthetic test performance as field-validated performance.
