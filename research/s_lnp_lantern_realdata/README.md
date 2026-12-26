# LNP / IPIND Real-Data Research Module

## Downloaded source

Repository: https://github.com/AsalMehradfar/LANTERN (MIT code repository).

The local clone is stored under `research-data/LANTERN/` and includes:
- `AGILE.csv`: 1,100 ionisable-lipid formulations with SMILES and transfection target.
- `CisTrans.csv`: 200 rows; all 200 canonical structures are exact matches to structures in AGILE, so this file is not an independent external test set.
- Precomputed expert descriptors and Morgan/other model checkpoints from the original LANTERN project.

The LANTERN README reports a published framework result (MLP with combined Morgan fingerprints and expert descriptors) of R²=0.8161 and Pearson r=0.9053. This is the authors' reported benchmark, not a result independently reproduced by PetroPalaToos.

## Our independent baseline

Run:

```powershell
python -m research.s_lnp_lantern_realdata.run
```

The new pipeline generates Morgan radius-2, 2,048-bit fingerprints and evaluates a strict Bemis–Murcko scaffold split of AGILE (957 train / 143 test; 0 shared scaffolds). Current best baseline is ExtraTrees, R²=-0.1099, RMSE=3.4571, MAE=2.9451, Pearson r=0.4228. This weak result is retained; it shows that this compact fingerprint baseline does not generalise adequately to held-out scaffolds.

## Next model improvements

1. Reproduce the original LANTERN expert-descriptor + Morgan model in an isolated compatible environment (the existing Windows Python has a PyTorch/NumPy binary incompatibility and lacks DeepChem; the upstream inference script could not run as-is).
2. Audit the original paper's split and data provenance; avoid comparing random-row results to scaffold-held-out results.
3. Add LNPDB only after its downloadable data and licence are verified.
4. Require independent wet-lab batches for particle size/PDI, encapsulation, transfection, cytotoxicity and batch repeatability before a TRL-5 claim.

Public research data are not an independent wet-lab validation by PetroPalaToos and do not establish clinical performance.
