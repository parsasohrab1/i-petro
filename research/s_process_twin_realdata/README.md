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

## Interpretation and limitations

- Reported metrics are point-wise over highly autocorrelated time series; confidence intervals must be clustered by experiment before publication.
- This is a real mini-plant dataset, not a commercial distillation unit or customer site.
- Results support algorithm development and external benchmark validation, not a claim of operational readiness or TRL 5.
- Scenario/operating-point shift is intentional; the limited number of experiments requires replication on additional process assets.
