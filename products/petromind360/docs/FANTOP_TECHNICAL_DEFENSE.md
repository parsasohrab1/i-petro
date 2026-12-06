# PetroMind 360 — FanTop Technical Defense Package

**Product owner / proposer:** PetroPalatos  
**Scope:** Holding-level governance plus operating-company / complex-level deployment  
**Release:** Demonstration MVP extension — December 2026  
**Operating posture:** Read-only / Advisory; no control commands to PLC, DCS, SIS or other OT assets.

## 1. Executive proposition

PetroMind 360 is a modular intelligence and decision-support platform for petrochemical groups. It consolidates operational, process, quality, maintenance, utility, planning, security and market information into a common decision layer. The platform is designed to serve two connected management levels:

- **Holding:** portfolio KPIs, cross-site benchmarking, feedstock and product allocation scenarios, energy and water performance, risk and investment prioritization.
- **Operating company / complex:** unit-level monitoring, quality and utility analytics, equipment condition, constrained production planning and operator-facing recommendations.

The value proposition is not a replacement for DCS, SIS, LIMS, CMMS, ERP, historian or SOC. It is an analytics and decision-support layer that can use authorized data from these systems while preserving their existing authority and safety boundaries.

## 2. Fit to FanTop's seven need areas

| FanTop need area | PetroMind 360 coverage | Relevant modules | Demonstrable output |
|---|---|---|---|
| Smartification | Unified operational intelligence, anomaly detection and decision support | PetroDecision, PetroMonitor, PetroTwin | Holding/site dashboards, alerts and scenario comparisons |
| Process improvement and transformation | Constraint analysis, process performance and what-if evaluation | PetroTwin, PetroOptimize | Bottleneck and energy/throughput scenarios |
| Process know-how and product development | Quality prediction, grade deviation analysis and process/quality correlations | PetroQuality AI, PetroTwin | Predicted quality indicators and investigation support |
| Static and rotating equipment | Condition monitoring, anomaly triage and maintenance prioritization | PetroMonitor, PetroTwin | Condition indicators and inspection priorities |
| Electrical and instrumentation | Tag-level monitoring, instrument/data quality checks and OT-safe integration | PetroMonitor, PetroSecure AI | Tag health, bad-data flags and security event triage |
| Water, energy and environment | Water balance, effluent analytics, recycle opportunities and energy intensity | PetroWater AI, PetroOptimize | Water balance, effluent trend and energy KPIs |
| Chemicals and catalysts | Catalyst/chemical consumption tracking and correlation with operating conditions (subject to data availability) | PetroOptimize, PetroTwin, PetroQuality AI | Consumption intensity and operating-window comparison |

**Positioning:** the strongest cross-cutting entry point is the integrated smartification platform. For a first industrial pilot, select one measurable use case (for example water/effluent balance, energy intensity or quality deviation) rather than attempting to commission all nine modules at once.

## 3. Nine modules and functional boundaries

1. **PetroWater AI** — water intake/use/recycle/effluent balance; wastewater quality trend monitoring; anomaly flags; chemical and energy intensity analysis; reuse opportunity screening. It does not certify environmental compliance or replace laboratory measurements.
2. **PetroQuality AI** — prediction and early warning for selected product properties and grade deviations using laboratory results and process tags. It does not replace LIMS, release testing or the quality authority.
3. **PetroSecure AI** — OT asset inventory integration, security event correlation, access anomaly triage and security dashboarding. It is not an inline firewall, SIS, access-control controller or autonomous incident-response tool.
4. **PetroTwin** — validated process/equipment models and what-if scenarios. A model must not be described as a validated digital twin until calibrated and independently validated against site data.
5. **PetroOptimize** — constrained multi-objective advisory optimization for energy, rate and quality. Recommendations require operator review and approved operating envelopes.
6. **PetroMonitor** — online trend monitoring, data-quality flags, anomaly detection and maintenance triage. RUL claims require sufficient failure and maintenance history.
7. **PetroPlan** — feedstock and multi-grade production planning with capacity, demand, inventory, maintenance, logistics and contract constraints. The current demo endpoint is a simplified allocation heuristic, not a production scheduler.
8. **PetroMarket** — demand, competitor, export-market and reference-price intelligence. Every price observation must carry source, timestamp, currency, unit, basis and price type; a reference quote must never be represented as a completed transaction.
9. **PetroDecision** — holding/site KPI aggregation, scenario comparison, exception management and decision traceability.

## 4. Reference architecture and OT connectivity

### 4.1 Logical layers

1. **Source systems:** DCS/PLC tags through approved historian or OT data broker; laboratory/LIMS; CMMS/EAM; ERP; water/energy meters; environmental systems; SOC/SIEM; access-control logs; planning and market datasets.
2. **Controlled acquisition:** site-approved industrial DMZ and gateway; outbound-only or brokered transfer where feasible; allowlisted protocols and endpoints; service identities; certificate and key lifecycle management.
3. **Data foundation:** time-series store, relational metadata, asset/tag registry, unit dictionary, event store, data lineage and role-based access.
4. **Data validation and reconciliation:** timestamp normalization, unit conversion, range/rate checks, sensor status, missing/duplicate detection, cross-tag consistency and mass/energy-balance reconciliation. Every correction must retain raw value, adjusted value, method, timestamp and reason.
5. **Analytics:** rules, statistical process monitoring, anomaly detection, forecasting, quality models, constrained planning, validated digital-twin models and scenario analysis.
6. **Decision services:** recommendations with confidence, evidence, constraints, expected impact, expiry and human approval status.
7. **Experience layer:** site dashboard, holding dashboard, alerts, reports, audit trail and APIs.

### 4.2 Mandatory OT security principles

- No direct public-cloud-to-PLC/DCS connection and no inbound internet route into the control network.
- No control writes in this MVP. Any future closed-loop control is a separate safety-engineered project requiring formal hazard/risk review, management of change, cybersecurity review, validation and explicit plant authorization.
- Keep SIS independent; do not route recommendations through or around safety instrumented functions.
- Use network segmentation and an industrial DMZ; enforce allowlists, least privilege, MFA for privileged access and time-bounded vendor access.
- Separate IT and OT identities; store secrets in an approved vault; encrypt transfers; maintain signed software releases and vulnerability/patch processes.
- Log access, data reads, model versions, recommendation generation, operator acknowledgement and configuration changes.
- Define degraded-mode behavior: stale or invalid data must be visibly flagged and must not silently produce a recommendation.
- Conduct threat modeling, penetration testing and site cybersecurity approval before connecting to production data.

### 4.3 Data governance and quality

Each tag or dataset must have a named owner, source system, unit, sampling interval, timestamp/time zone, quality/status code, retention rule, criticality and permitted use. Model outputs must include model version, training/validation window, feature lineage, confidence or uncertainty, known limitations and monitoring thresholds. Data access must follow site policy and applicable confidentiality requirements.

## 5. Pilot proposal — gated 12–16 week planning estimate

This is an indicative planning range, not a delivery commitment. Actual duration depends on site access, data readiness, cybersecurity approvals and stakeholder availability.

| Gate | Indicative duration | Work | Exit evidence |
|---|---:|---|---|
| 0. Use-case selection | 1 week | Sponsor, site, process boundary, baseline KPI and value hypothesis | Signed use-case charter and owners |
| 1. Data and OT readiness | 2–3 weeks | Tag list, historian/LIMS/CMMS review, security architecture, data quality scan | Approved data map, access plan and gap register |
| 2. Read-only data foundation | 2 weeks | Gateway/broker, historian extract, metadata and audit trail | Reconciled sample dataset and connection test |
| 3. Baseline and model build | 3–4 weeks | KPI baseline, DVR, rules/model, process SME review | Model card, validation report and baseline |
| 4. Shadow / advisory trial | 3–4 weeks | Compare recommendations with actual outcomes; no control writes | Operator feedback, false-alarm and value assessment |
| 5. Acceptance and scale decision | 1–2 weeks | Cybersecurity, operations, IT and business review | Pilot acceptance, backlog and scale/no-scale decision |

### Pilot selection criteria

Prioritize a use case with: (a) an accountable process owner, (b) accessible historical and live-read data, (c) a measurable baseline, (d) a manageable safety/cybersecurity boundary, (e) a frequent decision or loss mechanism, and (f) a plausible route to value within one operating area.

Suggested first-pilot candidates:
- **PetroWater AI:** water/effluent balance and COD/TSS trend early warning, where validated measurements and flow data exist.
- **PetroOptimize:** energy intensity or utility consumption in one process unit.
- **PetroQuality AI:** early warning for one selected polymer/product property with sufficient synchronized lab and process history.

## 6. KPI framework and economic evaluation

No guaranteed savings or production uplift is claimed before establishing a site baseline. Baseline, target and acceptance threshold must be agreed with the plant before the pilot.

| Area | KPI | Definition / calculation | Required evidence |
|---|---|---|---|
| Water | Specific freshwater consumption | Freshwater intake / saleable production | Calibrated flow meters and production records |
| Water | Reuse ratio | Reused water / total eligible water demand | Water balance and meter reconciliation |
| Effluent | COD/TSS excursion rate | Count or duration outside approved operating/permit thresholds | Lab/online analyzer validation and site limits |
| Energy | Specific energy consumption | Energy consumed / saleable production, by agreed boundary | Meter data and production reconciliation |
| Production | Constraint loss | Lost production attributable to identified constraint | Production accounting and process engineer sign-off |
| Quality | First-pass conformance | Lots meeting agreed release criteria / total lots | LIMS and final release records |
| Maintenance | Alert precision | Confirmed actionable alerts / all alerts | Work orders and operator adjudication |
| Planning | Plan adherence | Actual production versus approved schedule | ERP/MES/production records |
| Security | Triage time | Time from event detection to qualified review | SOC/SIEM timestamps and incident records |
| Platform | Data availability | Valid expected samples / total expected samples | Historian and ingestion audit logs |

**Economic method:** annualized net benefit = validated utility/material savings + contribution margin from verified incremental saleable production + avoided maintenance/quality losses − recurring platform and operating costs. Avoid double counting. Use Finance-approved prices, contribution margins and cost bases. Report sensitivity ranges and attribution assumptions; do not monetize unverified model predictions.

## 7. MVP demonstration status and limitations

The current MVP includes a FastAPI service, a Persian RTL dashboard, nine module summaries, overview and scenario APIs, plus specialist demonstration endpoints for water balance, simple production allocation and sample OT security events. The enhanced executive view is served at /executive.

- All displayed readings, trends, alerts and events are synthetic demonstration data.
- The production allocation endpoint is a transparent rule-based illustration; it is not an industrial optimizer.
- The security event feed is fabricated; no SOC, SIEM, IDS or physical access system is connected.
- There is no live PLC/DCS/Historian connection and no write/control capability.
- The digital twin, predictive quality, RUL and market intelligence functions require site-specific datasets, calibration, validation and licensed/approved sources as applicable.

## 8. Acceptance and governance checklist

- Approved use-case charter, process boundary, RACI and data owner.
- Signed data dictionary and tag list with units and quality codes.
- Approved OT/DMZ architecture and cybersecurity risk assessment.
- DVR report and raw-to-adjusted data lineage.
- Model card, independent time-based validation and drift-monitoring plan.
- KPI baseline and acceptance thresholds approved by Operations and Finance.
- Human-in-the-loop workflow, recommendation expiry and audit logging.
- Training, operating procedure, support model, backup and incident response.
- Formal go/no-go review before any expansion beyond read-only advisory.

## 9. FanTop submission message

PetroMind 360 is proposed as a unified, modular intelligence platform that can address all seven FanTop need areas while allowing the holding company and its subsidiaries to deploy modules progressively. The recommended engagement is a joint technical workshop followed by a data-readiness assessment and a narrowly scoped, read-only pilot with jointly agreed KPIs. The first pilot should prove one operational outcome; expansion to the remaining modules should follow validated evidence and site approval.
