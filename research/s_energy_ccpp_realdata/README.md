# Energy / iEMS Real-Data Research Module

Dataset: UCI Combined Cycle Power Plant (ID 294), downloaded from the UCI repository into `research-data/uci-294-ccpp/`.

- 9,568 real plant observations
- Inputs: ambient temperature (AT), exhaust vacuum (V), ambient pressure (AP), relative humidity (RH)
- Target: net hourly electrical energy output (PE)
- Model: HistGradientBoosting; fixed 80/20 random holdout because the source file has no usable timestamp.

Current holdout metrics: R²=0.9656, RMSE=3.1587, MAE=2.2967. Model and full metrics are saved locally in `research-data/uci-294-ccpp/model_outputs/`.

Run: `python -m research.s_energy_ccpp_realdata.run`

Limit: this is a real combined-cycle power plant dataset, not refinery/petrochemical energy-accounting data. It does not establish measured savings or TRL 5. Customer-site fuel, steam and electricity meters, a time-aware baseline, and measurement/verification are still required.
