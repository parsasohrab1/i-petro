# ISIE 2027 – ApexAsset AI: conservative RUL lower bound on real run-to-failure data

**Data (real):** NASA IMS bearing run-to-failure experiments (Lee et al. 2007, IMS, University of Cincinnati). The per-snapshot feature tables used here come from the public
GitHub repository `bhavjeetsinghh/ims-bearing-label-free-early-warning` (MIT licence, citation required: Hora & Rezapour). The raw NASA files could not be downloaded
(the environment's network policy blocks NASA hosts); the feature tables are derived from them by the repository's `extract_features.py`.
Four documented failures: Test 1 bearings 3 and 4, Test 2 bearing 1, Test 3 bearing 3 (lives 345, 345, 164 and 1053 operating hours).

**Add-on (separate from the product's claimed functions):** a lower bound on the remaining useful life = point estimate − the (1−α) quantile of its past overestimation errors,
measured by inner leave-one-bearing-out prediction on the training bearings. The point estimate here is a monotone (isotonic) map of a smoothed log-RMS health index; the add-on works with any estimator.

**Validation:** leave-one-failure-out (train on three failures, test on the fourth), baselines: constant life, uncorrected estimate. `python -m pytest research/s_isie_apexasset`; results in `results.json`.
Synthetic series are used only in the unit tests.

| 4 held-out failures (mean) | overestimates in last 48 h | overestimates over the whole life | false alerts (alert ≤ 48 h while > 192 h remain) |
|---|---|---|---|
| constant life | 75 % | 75 % | 15 % |
| point estimate | 66 % | 48 % | 0 % |
| lower bound, α = 0.1 | **0 %** (all four failures) | 18 % (T2-B1: 55 %) | 23 % (T3-B3: 81 %) |
| lower bound, α = 0.2 | 37 % | 39 % | 0 % |

Limits: four failures only, one vibration feature, one estimator; the 10 % target is not met over the whole life, and the bound is conservative (quantile 115–184 h against lives of 164–1053 h).
Not done: raw vibration-waveform validation, Paderborn dataset integration, target-asset pilot, learned multi-feature RUL model and statistical significance testing.

## 2026-12-27 — cross-dataset extension

A second public feature-table source was obtained from https://github.com/bhavjeetsinghh/bearing-early-warning-transfer. The pinned source commit and SHA-256 hashes are recorded in source_manifest.json. The repository code is MIT-licensed; original NASA IMS, XJTU-SY and FEMTO/PRONOSTIA data remain subject to provider terms. Only derived feature tables were downloaded and used locally; no raw vibration files are redistributed.

- 4 NASA IMS failure trajectories, 12 evaluable XJTU-SY bearings and 17 evaluable FEMTO/PRONOSTIA bearings: 33 physical bearings and 62 axis/aggregate series.
- Three XJTU-SY bearings were excluded because they did not meet the minimum 120 valid snapshots after the trailing-invalid filter.
- Leave-one-physical-bearing-out keeps all axes of one bearing in the same fold. Leave-one-dataset-out tests transfer across IMS, XJTU-SY and FEMTO.
- Run-in snapshots 1–10 are excluded; baseline uses snapshots 11–60; monitoring begins at snapshot 61. The RMS-ratio alarm requires a sustained block of at least 1% of the monitored series (minimum 3 snapshots).

### Current transfer results

- Leave-one-bearing-out HI point RUL: MAE 67.23 h; overestimation on 81.9% of evaluated points. The constant-life baseline MAE is 56.15 h, so the HI point model does not beat the simple baseline.
- Leave-one-dataset-out HI point RUL: MAE 201.36 h; overestimation on 63.9% of points.
- The 90%-coverage lower bound collapses to approximately zero RUL (100% empirical coverage). It is safe but not useful as a maintenance horizon.
- RMS ratio 1.2 with any-axis policy detects 33.3% of bearings and produces false alarms on 60.6%. Ratio 2.0 with all-axis policy reduces false alarms to 30.3%, but detects only 33.3% and misses 36.4%.
- Per-bearing, per-dataset and threshold results are in transfer_results.json.

The extension is reproducible, but it fails the operational transfer gate. No model is approved for operational alarm use or TRL 5. Next work requires raw vibration waveforms, operating-condition context (speed/load/lubrication), frequency-domain and envelope features, and a chronological target-asset pilot with maintenance-team review.
