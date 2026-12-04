# TRIPOD+AI reporting checklist (adapted to educational prediction)

TRIPOD+AI (Collins et al., 2024, *BMJ*, 385, e078378) was written for clinical prediction models. Clinical items are adapted here: the outcome is the PISA 2022 mathematics score and the participants are 15-year-old students. Items that do not apply to an observational secondary analysis are marked "Not applicable".

| Item | Topic | How it is addressed | Location in manuscript |
|---|---|---|---|
| 1 | Title | Identifies the design (cross-sectional), the modelling approach, the population and the outcome | Title |
| 2 | Abstract | Structured abstract (Background, Methods, Results, Conclusions) | Abstract |
| 3a | Background and rationale | Low and unequal achievement; limits of linear models and dichotomised outcomes | Section 1 |
| 3b | Purpose of the models | Describe associations and out-of-sample predictive accuracy; not for decisions about individual students | Sections 1, 4.2 |
| 3c | Known differences between groups | Country differences in achievement and in questionnaire administration | Sections 1, 2.2 |
| 4 | Objectives | Four research questions (RQ1–RQ4) | Section 1 |
| 5a | Data source | PISA 2022 public-use student and school files; two-stage stratified sample | Section 2.1 |
| 5b | Dates of data collection | 2022 assessment cycle | Section 2.1 |
| 6a | Setting | 12 Latin American countries; Costa Rica excluded from the main analysis (missing ESCS) | Section 2.1; Table 1 |
| 6b | Eligibility | Students with a valid link to a sampled school | Section 2.1 |
| 6c | Treatments | Not applicable (observational data) | — |
| 7 | Data preparation | OECD questionnaire indices; school mean ESCS; senate weights | Sections 2.1, 2.2 |
| 8a | Outcome | Mathematics score, ten plausible values combined with Rubin's rules | Sections 2.1, 2.2 |
| 8b | Blinding of outcome assessment | Test scores are produced independently of the questionnaire predictors by design | — |
| 9a | Predictors | 34 indices in seven blocks; grade repetition and grade excluded to avoid outcome leakage | Section 2.2; Additional file 1: Table S2 |
| 9b | Timing of predictor measurement | Measured at the same time as the outcome (cross-sectional); stated as a limitation | Section 4.1 |
| 10 | Sample size | 85,466 students in 3,714 schools; no a priori calculation (secondary data) | Section 2.1; Table 1 |
| 11 | Missing data | Native handling in tree models; mean imputation with indicators in the linear model; multiple imputation as sensitivity analysis; structurally missing indices masked | Sections 2.2, 2.3, 2.5, 2.6 |
| 12a | Analytic data and survey design | Weights, plausible values and Fay-BRR replicate weights; reproduction of published means | Section 2.1; Figure 1; Additional file 1: Table S1 |
| 12b | Handling of predictors | No transformation in tree models; standardisation in the linear model; country indicators | Section 2.3 |
| 12c | Model type, building and tuning | Linear baseline, XGBoost (Optuna, 30 trials), LightGBM (untuned) | Section 2.3 |
| 12d | Heterogeneity across clusters | Leave-one-country-out validation; country-specific SHAP importance; Spearman correlations | Sections 2.4, 2.5 |
| 12e | Performance measures | Weighted out-of-sample R² and RMSE | Section 2.4 |
| 12f | Model updating | Not applicable | — |
| 12g | Validation | Five-fold cross-validation grouped by school; leave-one-country-out validation | Section 2.4 |
| 13 | Class imbalance | Not applicable (continuous outcome) | — |
| 14 | Fairness | Performance by country; gender and socioeconomic status examined as predictors | Sections 3.1–3.3 |
| 15 | Model output | Predicted score points; SHAP values in score points | Section 2.5 |
| 16 | Development versus evaluation data | Country shift assessed by leave-one-country-out validation | Section 3.1 |
| 17 | Ethics | Public, anonymised data; no further approval required | Section 2.1 |
| 18a | Funding | No external funding | Declarations |
| 18b | Competing interests | None | Declarations |
| 18c | Protocol | Analysis plan written before model training and archived with the code | Section 2.7 |
| 18d | Registration | Not registered | Section 2.7 |
| 18e | Data availability | OECD public-use files | Declarations |
| 18f | Code availability | Archived code repository with persistent identifier | Section 2.7; Declarations |
| 19 | Public involvement | Not applicable | — |
| 20a | Participant flow | 91,579 students in 13 countries; 85,466 in 12 countries after excluding Costa Rica | Section 2.1 |
| 20b | Participant characteristics | Weighted descriptive statistics by country | Table 1 |
| 20c | Development versus evaluation characteristics | Country-level descriptives and leave-one-country-out results | Table 1; Additional file 1: Table S3 |
| 21 | Number of participants per analysis | Reported for every specification | Tables 1, 4 |
| 22 | Full model | Hyperparameters reported; code archived | Section 2.3; Section 2.7 |
| 23a | Performance with uncertainty | SD across plausible values | Table 2 |
| 23b | Heterogeneity in performance | R² and bias by held-out country | Section 3.1; Figure 2b; Additional file 1: Table S3 |
| 24 | Model updating results | Not applicable | — |
| 25 | Interpretation | Associations, not causal effects | Sections 1, 4 |
| 26 | Limitations | Ten limitations listed | Section 4.1 |
| 27a | Usability | Not intended for decisions about individual students | Section 4.2 |
| 27b | Data quality | Non-administered indices; self-reported questionnaire data | Sections 2.2, 4, 4.1 |
| 27c | Future research | Longitudinal and experimental designs | Sections 4.2, 5 |
