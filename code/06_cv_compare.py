"""RQ1 and RQ3: predictive comparison of linear (M0), XGBoost (M1) and LightGBM (M2).

(a) 5-fold GroupKFold by school, pooled 12 countries, country dummies included.
(b) Leave-one-country-out (no country dummies): train on 11 countries, test on the held-out one.
Every model is fitted once per plausible value (10) and results are combined across PVs.
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from modeling import PVS, RESULTS, WEIGHT, design, fit, lgbm_model, linear_model, load, wr2, wrmse, xgb_model

df = load()
w, groups = df[WEIGHT].to_numpy(), df["CNTSCHID"].to_numpy()
MODELS = {"M0 linear": linear_model, "M1 XGBoost": xgb_model, "M2 LightGBM": lgbm_model}

# (a) Group k-fold by school
X = design(df)
folds = list(GroupKFold(n_splits=5).split(X, groups=groups))
rows = []
for pv in PVS:
    y = df[pv].to_numpy()
    for name, factory in MODELS.items():
        oof = np.empty(len(y))
        for tr, te in folds:
            oof[te] = fit(factory(), X.iloc[tr], y[tr], w[tr]).predict(X.iloc[te])
        rows.append({"pv": pv, "model": name, "R2": wr2(y, oof, w), "RMSE": wrmse(y, oof, w)})
    print(pv, "group-CV done", flush=True)
cv = pd.DataFrame(rows)
cv.to_csv(RESULTS / "cv_by_pv.csv", index=False)
summary = cv.groupby("model").agg(R2=("R2", "mean"), R2_sd_pv=("R2", "std"), RMSE=("RMSE", "mean"))
summary.to_csv(RESULTS / "table3_cv_performance.csv")
print(summary.round(4))

# (b) Leave-one-country-out
Xn = design(df, country_dummies=False)
rows = []
for pv in PVS:
    y = df[pv].to_numpy()
    for cnt in sorted(df.CNT.unique()):
        te = (df.CNT == cnt).to_numpy()
        for name in ("M0 linear", "M1 XGBoost"):
            pred = fit(MODELS[name](), Xn[~te], y[~te], w[~te]).predict(Xn[te])
            rows.append({"pv": pv, "CNT": cnt, "model": name, "R2": wr2(y[te], pred, w[te]),
                         "RMSE": wrmse(y[te], pred, w[te]), "bias": float(np.average(pred - y[te], weights=w[te]))})
    print(pv, "LOCO done", flush=True)
loco = pd.DataFrame(rows)
loco.to_csv(RESULTS / "loco_by_pv.csv", index=False)
loco_sum = loco.groupby(["CNT", "model"])[["R2", "RMSE", "bias"]].mean().unstack("model")
loco_sum.to_csv(RESULTS / "table4_loco.csv")
print(loco_sum.round(3).to_string())
