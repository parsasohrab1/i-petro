# Architecture — SteelMind AI

## Logical flow
Steel-plant sensors / condition-monitoring devices / historian / CMMS  
→ read-only connectors and batch ingestion  
→ validation, unit normalisation and time alignment  
→ time-series store + asset metadata  
→ feature extraction and anomaly/RUL model services  
→ alert/risk engine  
→ FastAPI  
→ React dashboard, exports and maintenance workflow.

## Services
1. **Ingestion:** CSV in MVP; OPC UA / historian connectors after site approval.
2. **Data quality:** missingness, staleness, range, flatline, timestamp and unit checks.
3. **Analytics:** robust statistical baselines and Isolation Forest as initial anomaly model; later supervised models only when labels are adequate.
4. **Alert service:** severity, asset criticality, persistence and deduplication.
5. **Application API:** assets, telemetry, analysis, alerts and audit events.
6. **Frontend:** asset overview, trends, alert workbench, asset detail and model-health view.
7. **Storage:** PostgreSQL for metadata/events; time-series extension or industrial historian remains a deployment choice.
8. **Security:** on-premise deployment, RBAC, audit, TLS and OT/IT segmentation.

## Deployment modes
- Developer mode: Docker Compose with synthetic telemetry.
- Pilot mode: on-premise VM or Kubernetes in an approved DMZ; read-only data bridge.
- Production mode: site-specific HA, backup/restore, identity provider, monitoring, vulnerability management and change control.

## Safety boundary
The MVP is advisory-only. It must not issue start/stop, setpoint, speed or other control commands. Human maintenance authority remains responsible for all work decisions.
