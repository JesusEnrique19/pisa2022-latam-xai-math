"""Robustness analyses added after internal review.

R1  Tuning on PV1: compare PV1 vs PV2-PV10 out-of-sample R2 (from cv_by_pv.csv).
R2  SHAP evaluation-sample variability: 5 independent samples of 12,000 students (PV1 model).
R3  Interaction stability: 5 independent samples of 2,000 students (PV1 model).
R4  Dependence curves and the self-efficacy x school-ESCS pattern across PV1-PV5.
R5  Population weights (final student weights) instead of senate weights (PV1-PV5).
R6  Excluding the three countries with structurally missing indices (GTM, PRY, SLV) (PV1-PV5).
R7  Multilevel linear baseline (random school intercept) under the same school-grouped folds (PV1).
"""
import itertools
import json
import warnings

import numpy as np
import pandas as pd
import shap
import statsmodels.formula.api as smf
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

from build_features import FEATURES
from modeling import PVS, RESULTS, SEED, WEIGHT, design, fit, load, wr2, xgb_model

warnings.filterwarnings("ignore")
OUT = {}
df = load()
X, w = design(df), df[WEIGHT].to_numpy()
main = pd.read_csv(RESULTS / "table5_shap_importance.csv", index_col=0)
main_top = set(main.index[:10])
CORE = list(main.index[:8])


def mean_abs(model, Xs, ws):
    sv = shap.TreeExplainer(model).shap_values(Xs)
    return pd.Series(np.average(np.abs(sv), axis=0, weights=ws), index=Xs.columns)[FEATURES], sv


def log(key, val):
    OUT[key] = val
    print(key, json.dumps(val, default=float)[:400], flush=True)


# R1
cv = pd.read_csv(RESULTS / "cv_by_pv.csv")
xg = cv[cv.model == "M1 XGBoost"].set_index("pv").R2
log("R1", {"R2_PV1": xg["PV1MATH"], "R2_PV2_10_mean": xg.drop("PV1MATH").mean(),
           "R2_PV2_10_min": xg.drop("PV1MATH").min(), "R2_PV2_10_max": xg.drop("PV1MATH").max()})

# R4 models (PV1-PV5) on the original evaluation sample, reused by R2/R3
rng0 = np.random.default_rng(SEED)
sample = np.sort(rng0.choice(len(df), size=12000, replace=False))
models, svs = {}, {}
for pv in PVS[:5]:
    models[pv] = fit(xgb_model(), X, df[pv].to_numpy(), w)
    _, sv = mean_abs(models[pv], X.iloc[sample], w[sample])
    svs[pv] = pd.DataFrame(sv, columns=X.columns)[FEATURES]
    print(pv, "fitted", flush=True)

# R2: 5 new independent evaluation samples (PV1 model)
rng = np.random.default_rng(SEED + 7)
imps = []
for k in range(5):
    s = np.sort(rng.choice(len(df), size=12000, replace=False))
    imps.append(mean_abs(models["PV1MATH"], X.iloc[s], w[s])[0].rename(f"s{k}"))
imps = pd.concat(imps, axis=1)
rhos = [spearmanr(imps[c], main.loc[FEATURES, "mean_abs_shap"]).statistic for c in imps]
top_overlap = [len(set(imps[c].sort_values(ascending=False).index[:10]) & main_top) for c in imps]
cvv = (imps.std(axis=1) / imps.mean(axis=1))
log("R2", {"spearman_vs_main_min": min(rhos), "spearman_vs_main_max": max(rhos), "top10_overlap": top_overlap,
           "core8_always_top8": all(set(imps[c].sort_values(ascending=False).index[:8]) == set(CORE) for c in imps),
           "max_cv_top15": cvv[main.index[:15]].max(), "median_cv_all": cvv.median()})

# R3: interactions on 5 independent samples of 2,000 (PV1 model)
names = list(X.columns)
fi = [names.index(f) for f in FEATURES]
tops = []
for k in range(5):
    s = np.sort(rng.choice(len(df), size=2000, replace=False))
    iv = shap.TreeExplainer(models["PV1MATH"]).shap_interaction_values(X.iloc[s])
    pairs = sorted(((np.average(np.abs(iv[:, a, b]) * 2, weights=w[s]), names[a], names[b])
                    for a, b in itertools.combinations(fi, 2)), reverse=True)
    tops.append([f"{p[1]}x{p[2]}" for p in pairs[:3]])
log("R3", {"top3_by_sample": tops,
           "MATHEFFxSCH_ESCS_first": sum(t[0] in ("MATHEFFxSCH_ESCS", "SCH_ESCSxMATHEFF") for t in tops)})

# R4: dependence curves across PVs
Xs = X.iloc[sample][FEATURES].reset_index(drop=True)
ws = w[sample]
curves = {}
for v in ["MATHEFF", "WORKPAY", "EXERPRAC", "CURIOAGR"]:
    m = Xs[v].notna()
    bins = pd.qcut(Xs.loc[m, v], 10, duplicates="drop")
    tab = pd.DataFrame({pv: pd.Series(svs[pv].loc[m, v].to_numpy(), index=bins.index).groupby(bins, observed=True)
                        .apply(lambda g: np.average(g, weights=ws[g.index])) for pv in svs})
    curves[v] = {"max_range_across_PVs_points": float((tab.max(axis=1) - tab.min(axis=1)).max()),
                 "curve_PV_means": tab.mean(axis=1).round(1).tolist()}
terc = pd.qcut(Xs["SCH_ESCS"], 3, labels=["low", "mid", "high"])
hi_eff = Xs["MATHEFF"] >= Xs["MATHEFF"].quantile(0.9)
gap = {pv: float(np.average(svs[pv].loc[hi_eff & (terc == "high"), "MATHEFF"], weights=ws[hi_eff & (terc == "high")])
                 - np.average(svs[pv].loc[hi_eff & (terc == "low"), "MATHEFF"], weights=ws[hi_eff & (terc == "low")]))
       for pv in svs}
log("R4", {"curves": curves, "selfeff_top_decile_gap_high_minus_low_SES_school_by_PV": gap})


# R5/R6: CV R2 and top-10 under alternative weights / samples
def spec(d, wcol, label):
    Xd, wd, g = design(d), d[wcol].to_numpy(), d["CNTSCHID"].to_numpy()
    folds = list(GroupKFold(n_splits=5).split(Xd, groups=g))
    s = np.random.default_rng(SEED).choice(len(d), size=min(12000, len(d)), replace=False)
    r2, imp = [], []
    for pv in PVS[:5]:
        y = d[pv].to_numpy()
        oof = np.empty(len(y))
        for tr, te in folds:
            oof[te] = fit(xgb_model(), Xd.iloc[tr], y[tr], wd[tr]).predict(Xd.iloc[te])
        r2.append(wr2(y, oof, wd))
        imp.append(mean_abs(fit(xgb_model(), Xd, y, wd), Xd.iloc[s], wd[s])[0])
    imp = pd.concat(imp, axis=1).mean(axis=1).sort_values(ascending=False)
    common = [f for f in imp.index if f in main.index]
    log(label, {"cv_R2": float(np.mean(r2)), "top10": list(imp.index[:10]),
                "jaccard_vs_main": len(set(imp.index[:10]) & main_top) / len(set(imp.index[:10]) | main_top),
                "spearman_vs_main": spearmanr(imp[common], main.loc[common, "mean_abs_shap"]).statistic,
                "core8_in_top10": [c for c in CORE if c in set(imp.index[:10])]})


spec(df, "W_FSTUWT", "R5_population_weights")
spec(df[~df.CNT.isin(["GTM", "PRY", "SLV"])].reset_index(drop=True), WEIGHT, "R6_excl_GTM_PRY_SLV")

# R7: multilevel linear baseline (random school intercept), PV1, same grouped folds; unweighted (statsmodels
# MixedLM has no sampling weights), compared with unweighted single-level OLS on the same folds.
imp_ = SimpleImputer(strategy="mean", add_indicator=True)
Z = imp_.fit_transform(df[FEATURES])
Z = StandardScaler().fit_transform(Z)
cols = [f"z{i}" for i in range(Z.shape[1])]
D = pd.DataFrame(Z, columns=cols)
D["CNT"], D["school"], D["y"] = df["CNT"].to_numpy(), df["CNTSCHID"].to_numpy(), df["PV1MATH"].to_numpy()
formula = "y ~ " + " + ".join(cols) + " + C(CNT)"
folds = list(GroupKFold(n_splits=5).split(D, groups=D.school))
pm, po = np.empty(len(D)), np.empty(len(D))
for k, (tr, te) in enumerate(folds):
    tr_d, te_d = D.iloc[tr], D.iloc[te]
    mm = smf.mixedlm(formula, tr_d, groups=tr_d["school"]).fit(method="lbfgs", reml=False)
    pm[te] = mm.predict(te_d)  # fixed part only: schools are unseen
    po[te] = smf.ols(formula, tr_d).fit().predict(te_d)
    print("R7 fold", k, flush=True)
ones = np.ones(len(D))
log("R7", {"R2_multilevel_unweighted": wr2(D.y.to_numpy(), pm, ones), "R2_ols_unweighted": wr2(D.y.to_numpy(), po, ones),
           "R2_multilevel_weighted_eval": wr2(D.y.to_numpy(), pm, w), "R2_ols_weighted_eval": wr2(D.y.to_numpy(), po, w)})

json.dump(OUT, open(RESULTS / "robustness_review.json", "w"), indent=1, default=float)
print("DONE")
