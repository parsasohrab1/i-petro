# CBM / Smart Plant — UTK-ASL Real-Data Module

## Downloaded dataset

Repository: https://github.com/UTK-ASL/Dataset_digital_twin_predictive_maintenance

- License: MIT (repository license)
- Data: Bently Nevada System1 and Cutsforth InsightCM testbed measurements
- System1 combined dataset: 21,137 source rows; 21,099 rows retained after dropping invalid timestamps
- Six labelled states: baseline, imbalance, eccentric rotor, bent shaft, faulted bearing, faulted coupling
- InsightCM includes four accelerometers, four thermocouples and tachometer readings; it is retained as a separate platform dataset pending schema and label alignment.

Local data path: `research-data/utk-asl-digital-twin/` (ignored by Git).

## Reproducible model

```powershell
python -m research.s_cbm_utk_realdata.run
```

The script holds out the last 30% of unique timestamps within each state, rather than randomly splitting adjacent windows. On the 6,407-row test set:

- ExtraTrees: accuracy 0.9671, macro-F1 0.9710
- HistGradientBoosting: accuracy 0.9674, macro-F1 0.9694
- Most-frequent baseline: accuracy 0.2858, macro-F1 0.0741

The saved model and complete classification report are under `research-data/utk-asl-digital-twin/model_outputs/`.

## Limits

This is one motor testbed with short measurement periods. It supports a real-data fault-state classification benchmark, but not independent-motor generalisation, RUL prediction or a customer-site TRL-5 claim. Cross-platform System1/InsightCM fusion requires alignment and validation before it is attempted.
