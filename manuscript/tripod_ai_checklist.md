# TRIPOD+AI reporting checklist (adapted to educational prediction)

Reference: Collins et al. (2024), BMJ 385:e078378. TRIPOD+AI was written for clinical prediction models, so the clinical items are adapted (outcome = PISA mathematics score; "participants" = students).
The "Where in manuscript" column is filled in once the manuscript is written; the "Evidence" column points to code and outputs.

| # | Item | Where in manuscript | Evidence |
|---|---|---|---|
| 1 | Title: identifies the prediction study, the population and the outcome | Title | — |
| 2 | Abstract: structured summary | Abstract | — |
| 3a | Background and rationale | Introduction | references_verified.txt |
| 3b | Purpose of the models (explanatory and predictive, not individual decisions) | Introduction (last paragraph) | fase2_plan_analisis.md |
| 3c | Known differences between subgroups (countries) | Introduction | OECD 2023 Vol I |
| 4 | Objectives (RQ1–RQ4) | Introduction | fase2_plan_analisis.md |
| 5a | Data source: PISA 2022, two-stage stratified sample | Methods: Data | 01, 02 |
| 5b | Dates of data collection (2022) | Methods: Data | — |
| 6a | Setting: 12 Latin American countries; Costa Rica excluded and why | Methods: Data | 03_build_dataset.py |
| 6b | Eligibility: 15-year-old students with a valid school link | Methods: Data | 03 |
| 6c | Treatments: not applicable (observational) | Methods | — |
| 7 | Data preparation: indices, school-mean ESCS, senate weights | Methods: Variables | build_features.py, 03 |
| 8a | Outcome: 10 plausible values in mathematics | Methods: Outcome | pisa_stats.py |
| 8b | Outcome assessed blind to predictors (by design of the test) | Methods | — |
| 9a | Predictors: 34 variables in 7 blocks; leakage exclusions (REPEAT, GRADE) | Methods; Table A1 | tableA1_predictors.csv |
| 9b | Predictors measured before the outcome? Cross-sectional; state the limitation | Discussion: Limitations | — |
| 10 | Sample size: 85,466 students and 3,714 schools; no a-priori calculation (secondary data) | Methods | table1_sample.csv |
| 11 | Missing data: native XGBoost handling, mean imputation + indicators (M0), MI m=5 (S3), structurally missing indices | Methods; Sensitivity | 08 (S3), 12_structural_missing.py |
| 12a | Analytic data: weighting, PV × BRR (Fay k = 0.5) | Methods: Statistical analysis | pisa_stats.py, table0 |
| 12b | Predictors handled in the models: no transformation; one-hot for country | Methods | modeling.py |
| 12c | Model type, building and tuning: OLS, XGBoost (Optuna, 30 trials), LightGBM | Methods | 05_tune_xgb.py, xgb_params.json |
| 12d | Heterogeneity across countries: LOCO, country SHAP, Spearman | Methods | 06, 07 |
| 12e | Performance measures: weighted R² and RMSE out-of-sample | Methods | modeling.py |
| 12f | Model updating: not applicable | — | — |
| 12g | Validation: GroupKFold by school (internal) and LOCO (external-like) | Methods | 06_cv_compare.py |
| 13 | Class imbalance: not applicable (continuous outcome) | — | — |
| 14 | Fairness: performance by country (LOCO); gender and ESCS as explicit predictors | Results; Discussion | table4_loco.csv |
| 15 | Model output: score points; SHAP in points | Methods | — |
| 16 | Differences between development and evaluation data: LOCO country shift | Results | table4_loco.csv |
| 17 | Ethics: public anonymised data; no ethics approval required | Declarations | — |
| 18a | Funding | Declarations | — |
| 18b | Conflicts of interest | Declarations | — |
| 18c | Protocol: pre-specified analysis plan (date) | Methods | fase2_plan_analisis.md |
| 18d | Registration: not registered; plan archived with the code (Zenodo) | Declarations | — |
| 18e | Data availability: OECD public files | Declarations | README.md |
| 18f | Code availability: GitHub + Zenodo DOI | Declarations | README.md, requirements.txt |
| 19 | Patient/public involvement: not applicable | — | — |
| 20a | Participant flow: 91,579 → 85,466 (CRI excluded) | Results; Table 1 | table1_sample.csv |
| 20b | Participant characteristics by country | Table 1 | table1_sample.csv |
| 20c | Comparison of development/evaluation data | Table 1, LOCO | — |
| 21 | Number of participants and outcome events per analysis | Tables 3, 4, 8 | — |
| 22 | Full model: hyperparameters reported; code available | Appendix | xgb_params.json |
| 23a | Performance with uncertainty (SD across PVs) | Table 3 | table3_cv_performance.csv |
| 23b | Heterogeneity in performance across countries | Table 4; Fig 2b | table4_loco.csv |
| 24 | Model updating results: not applicable | — | — |
| 25 | Interpretation: associations, not causal effects | Discussion | — |
| 26 | Limitations | Discussion | fase5_resultados.md |
| 27a | Usability: not for individual decisions | Discussion | — |
| 27b | Data quality issues: not-administered indices; self-report | Discussion | structural_missing.csv |
| 27c | Future research | Conclusion | — |
