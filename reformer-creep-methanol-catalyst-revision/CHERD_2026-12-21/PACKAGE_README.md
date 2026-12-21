# Repository update package: Revised CHERD manuscript + synthetic case study

Date: 2026-12-21
Manuscript: "Predictive Monitoring of Reformer Tube Creep and Methanol Catalyst
Degradation: Generic Methods for Natural Gas to Methanol Plants"
(Revised for Chemical Engineering Research and Design resubmission.)

## Contents of this package

- `manuscript/CHERD_Revised_Manuscript.docx` — full revised manuscript with
  continuous line numbering (every line numbered), 4 figures, 4 tables,
  verified reference list.
- `manuscript/CHERD_A_...docx` .. `CHERD_G_...docx` — companion documents:
  editorial assessment, outstanding author actions, revision summary,
  submission readiness, response to editor, cover letter / highlights /
  CRediT / declarations.
- `code/case_study.py` — reproducible synthetic verification case study
  (Python 3, numpy, scipy, matplotlib). Random seed 42. Run:
  `python3 case_study.py` (writes figures and results.json to ./case_study).
- `figures/` and `results/` — outputs generated on 2026-12-21.

## Important scientific note

All case-study numbers are SYNTHETIC verification results on documented
synthetic inputs with known injected degradations. They demonstrate estimator
identifiability and error sensitivity; they are NOT plant validation and must
not be presented as plant performance. The system is TRL 3.

## Suggested repo integration

1. Merge under a release folder, e.g. `publications/2026-cherd-methanol-creep/`.
2. Keep `code/` as a tracked, runnable artefact (CI optional: run with seed 42
   and diff results.json).
3. Link the manuscript from the repository README once the author approves the
   final text.
