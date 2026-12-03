# Beyond socioeconomic status: explainable ML of modifiable factors in mathematics achievement (PISA 2022, Latin America)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24763133.svg)](https://doi.org/10.5281/zenodo.24763133)

Archived version: https://doi.org/10.5281/zenodo.24763133 · Repository: https://github.com/JesusEnrique19/pisa2022-latam-xai-math

Reproducible code for the paper. All numbers, tables and figures are produced by the scripts below.

## Data
The OECD PISA 2022 public-use files are not redistributed here. Download the student questionnaire file (`STU_QQQ_SPSS.zip`) and the school questionnaire file (`SCH_QQQ_SPSS.zip`) from the OECD PISA 2022 database page and place them in `data/raw/`.

## Environment
Python 3.13. Run `pip install -r requirements.txt`. Everything runs on a laptop CPU with 6 threads and 16 GB RAM, in about 3 h end to end.

## Run order (from `code/`)
| Script | Output |
|---|---|
| 01_extract_latam.py | 13 Latin American countries extracted to parquet |
| 02_validate_oecd.py | Table 0: reproduction of the OECD published means (PV × Fay-BRR) |
| 03_build_dataset.py | Analytic file: 34 predictors and senate weights |
| 04_linear_baseline.py | Table 2: weighted OLS with BRR × PV SEs; ICC by country |
| 05_tune_xgb.py | Optuna tuning with GroupKFold by school (`results/xgb_params.json`) |
| 06_cv_compare.py | Tables 3–4: group CV and leave-one-country-out (10 PVs) |
| 07_shap.py | Tables 5–7: SHAP importance and stability (10 PVs, 5 seeds, 50 school bootstraps), permutation importance, country rankings, interactions |
| 08_sensitivity.py | Table 8: sensitivity analyses S1–S4 |
| 09_figures.py | Figures 1–6 |
| 11_descriptives.py | Table 1 and Table A1 |
| 12_structural_missing.py | Robustness to indices not administered in some countries |
| 14_robustness.py | Post hoc robustness checks: tuning on PV1, SHAP/interaction subsamples, PVs, population weights, excluding countries with missing indices |
| 15_multilevel_baseline.py | Random-intercept linear baseline under the same school-grouped folds |
| 13_build_docx.py | Builds the Word manuscript and supplementary file (local only) |
| 10_verify_refs.py | Checks every reference DOI against Crossref |

Pre-specified analysis plan: `docs/analysis_plan_prespecified_es.md` (Spanish). Results tables in `results/`, figures in `figures/`, TRIPOD+AI checklist and verified references in `manuscript/`.

Fixed seed: 20221. Shared helpers: `pisa_stats.py` (Rubin and BRR), `modeling.py` (models), `build_features.py` (predictor definitions).
