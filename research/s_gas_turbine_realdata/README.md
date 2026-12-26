# Gas Turbine Real-Data Research Module

This module builds reproducible baselines on two distinct UCI datasets for the i-Petro gas-turbine product.

## Data

- UCI 551: 36,733 hourly measurements from a real gas turbine in Türkiye (2011–2015), CC BY 4.0, DOI 10.24432/C5WC95. Five annual CSVs are stored locally under `research-data/uci-551-gas-turbine/`.
- UCI 994: 71,225 experimental rows from a 3-kW commercial micro gas turbine. Stored locally under `research-data/uci-994-micro-gas-turbine/`. This is a separate asset class and is not merged with UCI 551.

## Run

```powershell
python -m research.s_gas_turbine_realdata.run
```

Requires pandas, numpy, scikit-learn and joblib.

## Validation design

UCI 551 uses a chronological split: 2011–2013 train, 2014–2015 holdout. The script compares a mean baseline, ExtraTrees and HistGradientBoosting for TEY, CO and NOX. Models and metrics are written locally under `research-data/uci-551-gas-turbine/model_outputs/`.

UCI 994 uses the official experiment split (train: ex_1, ex_9, ex_20, ex_21, ex_23, ex_24; test: ex_4, ex_22). Current implementation is a simple static baseline, not a transient digital twin.

## Important limits

- UCI 551 does not include component run-to-failure or fault labels; it cannot establish RUL or failure diagnosis.
- NOX chronological holdout performance is currently poor (negative R²); do not deploy this model as a validated NOX predictor.
- UCI 994 is a 3-kW microturbine, not an industrial utility-scale turbine.
- These public-data experiments do not establish TRL 5. Customer-site historian/Mark VIe data, maintenance labels, an operational pilot and operator review remain necessary.
