# Business Requirements — SteelMind AI

## 1. Business problem
Steel plants depend on rotating assets whose degradation can cause unplanned stoppages, production losses, quality instability and reactive maintenance costs. Relevant signals are often distributed across historians, condition-monitoring systems, laboratory records and CMMS/work-order systems.

## 2. Business objective
Provide maintenance and reliability teams with a single, auditable decision-support layer that identifies abnormal asset behaviour early, prioritises inspection and connects evidence to maintenance action.

## 3. Target users
- Reliability and maintenance manager
- Condition-monitoring engineer
- Mechanical/electrical maintenance engineer
- Production/area supervisor
- Plant OT/IT and cybersecurity administrator
- MSTID / industrial innovation evaluator

## 4. Initial asset scope
Select one asset class for the first pilot: motor-pump trains, fans, compressors or gearbox/bearing assemblies. Do not start with every plant asset simultaneously.

## 5. Business requirements
| ID | Requirement | Priority |
|---|---|---|
| BR-01 | Integrate read-only historian/CSV telemetry | Must |
| BR-02 | Maintain asset hierarchy and sensor mapping | Must |
| BR-03 | Detect abnormal behaviour and explain alert drivers | Must |
| BR-04 | Rank assets by risk and operational criticality | Must |
| BR-05 | Link alerts to maintenance notes/work orders | Must |
| BR-06 | Provide audit trail and role-based access | Must |
| BR-07 | Estimate RUL when sufficient labelled degradation data exists | Should |
| BR-08 | Support multi-site fleet benchmarking | Could |

## 6. Value hypotheses (not yet proven)
- Earlier detection of developing faults.
- Fewer nuisance alarms through contextual thresholds and data-quality checks.
- Better prioritisation of maintenance work.
- Reduced unplanned downtime and maintenance cost.

No percentage savings or downtime reduction may be claimed until measured in a controlled pilot.

## 7. Pilot definition
One steel plant, one production area, one asset class, 10–30 assets where practical, and a 8–12 week shadow-mode evaluation after data access and baseline definition. Exact asset count and duration are to be agreed with the industrial host.

## 8. Acceptance criteria
- Data ingestion completeness and timestamp integrity measured.
- Every alert traceable to input signals, model version and threshold.
- Alerts reviewed by designated plant experts.
- Model performance compared with rule-based and historical baselines.
- No write access to PLC/DCS in MVP.
- Security review and deployment sign-off completed.
