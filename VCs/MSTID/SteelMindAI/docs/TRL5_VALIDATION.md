# TRL 5 Validation and Evidence Plan

## Current honest status
The project is at concept/specification and starter-implementation stage. A software skeleton and synthetic demonstration do not establish TRL 5. Target: validate the integrated solution in a relevant steel-industry environment.

## Work packages
| WP | Months | Output | Evidence |
|---|---:|---|---|
| WP1 Use-case and data access | 1 | Selected asset class, data dictionary, access approval | Signed use-case and data protocol |
| WP2 Data pipeline | 1–2 | Read-only ingestion, quality dashboard | Data-quality report |
| WP3 Baseline analytics | 2–3 | Threshold and anomaly baselines | Reproducible benchmark |
| WP4 Expert calibration | 3–4 | Labelled alert review and model tuning | Expert adjudication log |
| WP5 Relevant-environment pilot | 4–5 | Shadow-mode site deployment | Deployment and OT/IT security evidence |
| WP6 Verification | 5–6 | Final model card and pilot report | Metrics, limitations, acceptance sign-off |

## Required metrics
- Telemetry availability and data-quality pass rate.
- Event-level precision, recall and false alerts per asset-week.
- Detection lead time against known maintenance events.
- Alert acknowledgement and expert usefulness.
- RUL MAE / coverage only if adequate run-to-failure labels exist.
- Drift, calibration and performance by asset subtype / operating regime.

## Validation rules
- Split by time and, where possible, by asset; prevent leakage.
- Compare with simple rule-based and maintenance-team baselines.
- Report confidence intervals and class imbalance.
- Separate synthetic benchmark results from real-site results.
- Document unavailable signals and failure modes.
- No claims of prevented downtime or cost savings without a measured counterfactual or approved M&V method.

## TRL 5 exit gate
A representative prototype is integrated and validated in a relevant environment; plant experts review results; data, model, cybersecurity and operational evidence are documented. If industrial data or a relevant test environment is not secured, report the actual lower TRL rather than claiming TRL 5.
