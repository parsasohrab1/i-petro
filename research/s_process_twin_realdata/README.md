# Process Twin — real continuous-distillation benchmark

## Dataset integrated locally

- Source: Zenodo record 17628963, DOI 10.5281/zenodo.17628963
- Title: Time series data with and without anomalies from a continuous distillation plant
- Licence: CC BY 4.0
- Contents: 28 experiments across three scenarios, 630 hours of mini-plant operation; sensor/actuator time series plus experiment metadata and anomaly annotations.
- Archive SHA-256: 8076E5CEC0C1137AB0902C305A2603A4C4EC672308DB563FF9749A9B9A7A34EC
- The raw ZIP is kept locally under research-data/continuous-distillation-tum/ (Git-ignored); extracted CSVs and fitted model bundles are under C:\Temp\iemsdata\ptwin/ (not committed).

## Reproduce

On the development PC, after extraction:

    python -m research.s_process_twin_realdata.run --data-dir "C:\Temp\iemsdata\ptwin\ContinuousDistillationData" --model-dir "C:\Temp\iemsdata\ptwin\model_outputs" --archive "research-data\continuous-distillation-tum\ContinuousDistillationData.zip"

The runner trains a class-balanced SGDClassifier model on labelled experiments from other operating points, holds out each anomalous experiment and its operating point, selects the alert threshold by maximizing recall subject to a 10% group-OOF false-alarm ceiling (not a guarantee on unseen assets), compares with Isolation Forest and a robust max-|z| baseline, saves metrics to results.json and fitted model bundles locally.

## Second external benchmark: batch distillation

- Current dataset record: Zenodo 19520510, version 1.1.0, CC BY 4.0.
- 119 experiments, 3 mixtures, 50 mixture/operating-point groups and 695,006 one-second time points.
- Downloaded and MD5-verified selected process modalities: anomaly labels/metadata, 18 sensor channels, 13 actuator channels, sensor-uncertainty files, ambient conditions, mixture and plant information, and operation logs (162,875,157 bytes).
- Audio and image archives were intentionally excluded; they account for most of the full multi-modal archive. The selected process modalities are enough for a first cross-mixture anomaly benchmark.
- Extracted data are local-only under C:\bd\raw; process-only model bundles are under C:\bd\models and uncertainty-aware bundles are under C:\bd\models_uncertainty.
- Runner: research/s_process_twin_realdata/run_batch_distillation.py
- Validation design: leave-one-mixture-out, keeping every experiment from the held-out mixture completely outside training; features include 31 sensor/actuator channels plus 19 uncertainty/interpolation-quality channels, first differences and causal 10-second rolling means at a 5-second stride; training is capped at 50 samples per class per experiment.

Reproduce on the development PC:

    python -m research.s_process_twin_realdata.run_batch_distillation --data-dir "C:\bd\raw" --model-dir "C:\bd\models_uncertainty" --output "research\s_process_twin_realdata\batch_distillation_uncertainty_results.json"

### Batch-distillation benchmark result

- Process-only ExtraTrees: macro ROC-AUC 0.654, average precision 0.360, F1 0.355, recall 0.426, false-alarm rate 20.5%.
- Uncertainty-aware ExtraTrees: ROC-AUC 0.634, average precision 0.361, F1 0.305, recall 0.253, false-alarm rate 11.0%. Adding uncertainty/interpolation features reduced false alarms by 46%, but also reduced recall and F1.
- Robust-z baseline: ROC-AUC 0.585, F1 0.050. Linear SGD baseline is retained in batch_distillation_sgd_baseline_results.json.
- Important failure: on the binary ethanol/propan-2-ol holdout, process-only F1 is 0.069 (31.7% false alarms) and uncertainty-aware F1 is 0.013 (18.1% false alarms). Both fail this mixture-transfer test.
- PDI702 and its uncertainty channel (±ΔPDI702) rank among the most important features across all three mixture holdouts. These are predictive associations, not causal findings.
- Full ablation and per-mixture evidence: batch_distillation_model_comparison.json. Six unit tests pass. Neither model is approved for operational alarms.

## Interpretation and limitations

- Reported metrics are point-wise over highly autocorrelated time series; confidence intervals must be clustered by experiment before publication.
- This is a real mini-plant dataset, not a commercial distillation unit or customer site.
- Results support algorithm development and external benchmark validation, not a claim of operational readiness or TRL 5.
- Scenario/operating-point shift is intentional; the limited number of experiments requires replication on additional process assets.
