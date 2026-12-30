# IntelliLift — full-cohort Petrobras 3W v2.0.0 benchmark

## Data provenance and placement

- Source: https://github.com/petrobras/3W
- Pinned upstream commit: ecf94f62529355e07c358bac51edea903ebaa694
- Dataset version: 2.0.0 (confirmed by upstream dataset.ini).
- Licence: CC BY 4.0; attribute Petrobras.
- Full real cohort downloaded locally: 1,119/1,119 Parquet files, 515,965,508 bytes, 40 physical well IDs.
- Every local file matches its pinned upstream Git blob. Per-file SHA-256, Git blob IDs and status are recorded in full_dataset_manifest.json.
- Local raw data: research-data/intellilift/petrobras-3w-v2.0.0/dataset (Git-ignored; not committed).
- Simulated and hand-drawn cohorts are intentionally excluded from the reported real-data benchmark.
- The previous 114-file subset manifest remains as historical provenance only; it is no longer the training cohort.

## Dataset scope and labels

The full real cohort contains 594 normal instances and 525 event instances. All nine event types are represented:
- Class 0: normal.
- Classes 1–9: steady-state undesirable events.
- Labels 101–109: transient conditions for events 1–9.
- Unknown labels are excluded from supervised fitting.
- The operational state label is not used as a model input.

The 27 process channels cover choke openings, valve states, pressures, temperatures, service-pump and gas-lift flow rates. The dataset paper describes real records sourced from Petrobras PIMS/AVEVA PI environments, with linear interpolation to a nominal 1 Hz. It also notes that frozen/missing values are not preprocessed and that tag mappings and original PIMS units were not independently verified. The dataset represents satellite-type offshore production wells and can include natural and artificial lift operation; it is not an ESP/rod-pump failure benchmark.

## Feature pipeline and validation

- Source sampling: one row every 180 seconds (3 minutes).
- First 30 minutes: unsupervised per-instance baseline warm-up; excluded from scoring.
- 27 sensor channels; 219 trailing-only features, including levels, robust baseline deviations, deltas, rolling statistics, missingness and engineered process relationships.
- Broad physical-range checks use the 3W variable definitions; invalid values are marked missing.
- Binary event detection: 5-fold GroupKFold by physical well; all 40 wells are represented and no well appears in both train and test within a fold.
- Event-type classification: 5-fold GroupKFold by physical well on labelled event rows (33 wells).
- 30-minute early warning: only pre-onset observations are included; 5-fold GroupKFold by physical well (34 eligible wells).
- This is retrospective cross-well validation, not a sealed independent test or chronological customer-site trial.

## Full-cohort results — binary event detection

HistGradientBoosting and ExtraTrees were compared. ExtraTrees was selected by cross-well Average Precision.

| Model | Average Precision | ROC-AUC |
|---|---:|---:|
| ExtraTrees (selected) | 0.6935 | 0.6853 |
| HistGradientBoosting | 0.6216 | 0.6045 |

Selected ExtraTrees threshold trade-offs:
- Threshold 0.50: precision 61.1%, recall 72.2%, F1 66.2%, row-level false-positive rate 44.9%; 60.4% of normal instances have at least one alert.
- Threshold 0.70: precision 74.7%, recall 21.4%, F1 33.3%, row-level false-positive rate 7.1%; 13.1% of normal instances have at least one alert.
- Threshold 0.90: precision 92.0%, recall 12.4%, F1 21.8%, row-level false-positive rate 1.1%.

The threshold trade-off is material: high precision requires sacrificing most event recall. Event-level recall at threshold 0.70 is highly class-dependent: class 2 = 86.4%, class 8 = 71.4%, class 4 = 24.2%, class 7 = 2.8%, class 9 = 1.8%; classes 1, 3 and 6 were not detected in the held-out-well predictions at this threshold. The detector is research-only.

## 30-minute early-warning model

Target: an undesirable event onset within the next 30 minutes, with post-onset rows excluded.
- Evaluation rows: 69,904; positive rows: 1,041 (1.49% prevalence); 107 event instances and 594 normal instances.
- Average Precision: 0.0206; ROC-AUC: 0.5513.
- At threshold 0.70: precision 2.43%, recall 17.0%, row-level false-positive rate 10.3%; event-instance detection 20.6%, normal-instance false-alarm rate 16.0%.

This model is only marginally better than the low event prevalence baseline and is not suitable for operational warning.

## Post-onset event-type classifier

The model classifies the event type only after an event-labelled observation is present; it is not an early-warning model.
- 482 event instances, 79,407 labelled event rows, all nine classes, 33 wells.
- 5-fold GroupKFold by physical well.
- Accuracy 54.7%; macro-F1 33.8%; weighted-F1 57.4%; balanced accuracy 46.7%; top-2 accuracy 78.4%.
- Per-class recall: class 1 = 19.2%, 2 = 78.8%, 3 = 0%, 4 = 2.1%, 5 = 69.2%, 6 = 0%, 7 = 51.2%, 8 = 100.0%, 9 = 99.7%.

The classifier is unreliable for several important classes (especially 3, 4 and 6). It may only be used as a research triage aid after a binary review flag; it must not determine an autonomous operating response.

## Inference and model artifacts

Local-only model artifacts:
- research-data/intellilift/intellilift_event_model.joblib
- research-data/intellilift/intellilift_early_warning_model.joblib
- research-data/intellilift/intellilift_event_type_model.joblib

Example offline inference:
    python -m research.s_pet_intellilift.predict "<path-to-WELL-parquet>" --event-type-model research-data/intellilift/intellilift_event_type_model.joblib --output research-data/intellilift/inference_output.csv

The event-type model is applied only to rows classified as review_required. Inference is non-actuating and outputs watch/review states only. Smoke tests on one event and one normal instance passed; they are not validation evidence.

## External benchmark context

The 3W Dataset 2.0.0 paper describes the data sources, labels, 27 variables, instance types and important provenance limitations. A separate public held-out-well protocol reports a large gap between random splits and whole-well splits (macro-F1 0.991 vs 0.295 on its development experiment), illustrating why row-random evaluation is unsafe. Its results are self-evaluated and not peer-reviewed, and its metrics are not directly comparable to this run.

## Readiness and next gate

- Declared product TRL remains 4; independently verified TRL 5 is not established.
- The public 3W benchmark covers offshore production/gas-lift process behaviour; it does not establish ESP or rod-pump-specific failure prediction.
- Binary detection still has a severe recall/false-alarm trade-off; the 30-minute forecast and some event classes fail the acceptance gate.
- No live control, autonomous intervention or production alarm use is approved.
- Next gate: use a pre-registered chronological/held-out-well test not reused during development, obtain target-asset historian and lift-system context (ESP/rod-pump/gas-lift), measure alarm cost with operators, then run a monitored customer pilot.

## Reproduce

    python -m research.s_pet_intellilift.train research-data/intellilift/petrobras-3w-v2.0.0/dataset
    python -m research.s_pet_intellilift.train_early_warning
    python -m research.s_pet_intellilift.train_event_type
    python -m pytest -q research/s_pet_intellilift/tests


## Alarm episode layer (research-only)

The offline inference path now adds a configurable persistence and hysteresis layer on top of point-level model probabilities. By default, an alarm episode is raised after 2 consecutive samples at or above 0.70 and cleared after 2 consecutive samples below 0.50. At the dataset's 180-second sampling interval, each dwell period is 6 minutes. The output includes `alarm_state`, `alarm_transition`, and `alarm_episode_id`; thresholds and dwell counts can be changed through CLI arguments.

Example:

```powershell
python -m research.s_pet_intellilift.predict "<path-to-WELL-parquet>" --activate-samples 2 --clear-samples 2 --alarm-threshold 0.70 --clear-threshold 0.50 --output research-data/intellilift/inference_output.csv
```

This layer is a noise-control mechanism, not evidence that the underlying detector is operationally acceptable. It has unit-test coverage for activation, clearing, episode numbering, and invalid hysteresis settings. The persistence settings have **not** yet been selected through an independent held-out-well operational-cost evaluation; do not use them for live alarms or automatic control.


### Related ESP literature and independent reviewer gate (2026-12-30)

- [SPE-232103-MS](https://doi.org/10.2118/232103-MS), public abstract: ESP failure-mode classification on operational field data, with chronological, grouped-well and rolling evaluation. Grouped splitting alone is not a novelty claim.
- [SPE-236658-MS](https://doi.org/10.2118/236658-MS), public abstract: case study of 62 ESP-equipped wells and 30-day risk screening; retrospective holdout 290 observations including 11 positive windows. The sensitivity-oriented configuration identified 10 of 11 but reported precision about 5.8% and approximately 16 false alarms per detection. Its well-month risk windows and ratio of false alerts to detections are not comparable to our row-level FPR or instance alarm fraction. Full methods have not been reviewed.
- The 1,119 real 3W instances are from 40 physical wells, not 1,119 wells and not an ESP-specific cohort. Public 3W research is distinct from verified lift-specific field validation. No superiority or clinical/operational transfer claim follows from the literature.

Reviewer checklist before a new offline test: fix the independent holdout by well and time; freeze feature/model and thresholds using development only. Report row-level FPR with negative-row counts, normal-instance alert fraction with normal-instance counts, deduplicated false alarm episodes per observable well-day (defined exposure and dwell/clear rule), detected events and lead-time distribution with event counts, and recall/uncertainty for rare classes separately. Do not equate any of these denominators. Obtain an operator-approved maximum review burden and minimum rare-event recall before opening the test, leave all unmeasured operational metrics pending, compare to current practice only after data rights and matched event labels are established. This is a proposed review protocol, not a customer pilot, deployed alert, control capability or TRL 5 evidence.
