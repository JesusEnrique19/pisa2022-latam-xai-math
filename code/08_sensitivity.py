"""Pre-registered sensitivity analyses (PV1-PV5, XGBoost, 5-fold GroupKFold by school).

S1  + REPEAT and GRADE (leakage-prone, excluded from main model)
S2  13 countries incl. Costa Rica, HOMEPOS replaces ESCS (and school-mean HOMEPOS replaces school-mean ESCS)
S3  Multiple imputation (IterativeImputer, m = 5) instead of XGBoost's native missing-value handling
S4  ICT sub-sample (ARG, BRA, CHL, DOM, PAN, URY) with the ICT questionnaire indices added
Each spec reports CV R2 and the top-10 SHAP set; overlap with the main model is the Jaccard index.
"""
import numpy as np
import pandas as pd
import shap
from sklearn.experimental import enable_iterative_imputer  # noqa: F401
from sklearn.impute import IterativeImputer
from sklearn.model_selection import GroupKFold

from build_features import FEATURES
from modeling import ROOT, RESULTS, SEED, WEIGHT, fit, load, wr2, xgb_model

PVS5 = [f"PV{i}MATH" for i in range(1, 6)]
ICT = ["ICTRES", "ICTSUBJ", "ICTEFFIC", "ICTQUAL", "ICTENQ", "ICTFEED", "ICTOUT", "ICTWKDY", "ICTWKEND", "ICTINFO", "ICTREG"]
main_top = set(pd.read_csv(RESULTS / "table5_shap_importance.csv", index_col=0).index[:10])
rng = np.random.default_rng(SEED)


def evaluate(df, feats, label, X_override=None):
    X = X_override if X_override is not None else df[feats].astype("float32")
    X = pd.concat([X.reset_index(drop=True),
                   pd.get_dummies(df["CNT"], prefix="CNT", drop_first=True, dtype="float32").reset_index(drop=True)], axis=1)
    w, groups = df[WEIGHT].to_numpy(), df["CNTSCHID"].to_numpy()
    folds = list(GroupKFold(n_splits=5).split(X, groups=groups))
    r2, imps = [], []
    sample = rng.choice(len(df), size=min(8000, len(df)), replace=False)
    for pv in PVS5:
        y = df[pv].to_numpy()
        oof = np.empty(len(y))
        for tr, te in folds:
            oof[te] = fit(xgb_model(), X.iloc[tr], y[tr], w[tr]).predict(X.iloc[te])
        r2.append(wr2(y, oof, w))
        sv = shap.TreeExplainer(fit(xgb_model(), X, y, w)).shap_values(X.iloc[sample])
        imps.append(pd.Series(np.average(np.abs(sv), axis=0, weights=w[sample]), index=X.columns)[feats])
    imp = pd.concat(imps, axis=1).mean(axis=1).sort_values(ascending=False)
    top = list(imp.index[:10])
    row = {"spec": label, "n_students": len(df), "n_countries": df.CNT.nunique(), "cv_R2": np.mean(r2),
           "top10": "; ".join(top), "jaccard_vs_main": len(set(top) & main_top) / len(set(top) | main_top)}
    print(row, flush=True)
    return row, imp


rows = []
base = load()
rows.append(evaluate(base, FEATURES, "Main specification")[0])

# S1
rows.append(evaluate(base, FEATURES + ["REPEAT", "GRADE"], "S1 + REPEAT, GRADE")[0])

# S2
all13 = load(include_cri=True)
all13["SCH_HOMEPOS"] = all13.groupby("CNTSCHID")["HOMEPOS"].transform("mean")
f2 = [f for f in FEATURES if f not in ("ESCS", "SCH_ESCS")] + ["HOMEPOS", "SCH_HOMEPOS"]
rows.append(evaluate(all13, f2, "S2 13 countries, HOMEPOS for ESCS")[0])

# S3: m = 5 imputations, importance averaged (one PV set per imputation for tractability)
imp_rows = []
for m in range(5):
    Xi = pd.DataFrame(IterativeImputer(random_state=SEED + m, max_iter=10, sample_posterior=True)
                      .fit_transform(base[FEATURES]), columns=FEATURES).astype("float32")
    r, _ = evaluate(base, FEATURES, f"S3 imputation {m + 1}", X_override=Xi)
    imp_rows.append(r)
s3 = pd.DataFrame(imp_rows)
rows.append({"spec": "S3 multiple imputation (m=5, mean)", "n_students": len(base), "n_countries": base.CNT.nunique(),
             "cv_R2": s3.cv_R2.mean(), "top10": " | ".join(s3.top10), "jaccard_vs_main": s3.jaccard_vs_main.mean()})

# S4
ict = pd.read_parquet(ROOT / "data" / "processed" / "stu_latam.parquet", columns=["CNTSTUID", *ICT])
sub = base[base.CNT.isin(["ARG", "BRA", "CHL", "DOM", "PAN", "URY"])].merge(ict, on="CNTSTUID", how="left").reset_index(drop=True)
r, imp = evaluate(sub, FEATURES + ICT, "S4 ICT sub-sample (+ICT indices)")
r["best_ICT_rank"] = int(min(list(imp.index).index(v) for v in ICT) + 1)
rows.append(r)
imp.to_csv(RESULTS / "sens_ict_importance.csv")

pd.DataFrame(rows).to_csv(RESULTS / "table8_sensitivity.csv", index=False)
print(pd.DataFrame(rows)[["spec", "n_students", "cv_R2", "jaccard_vs_main"]].round(3).to_string(index=False))
