"""RQ2-RQ4: SHAP importance, stability, permutation check, country rankings and interactions (XGBoost, M1).

Stability rule (pre-registered): a factor is 'robust top-10' if it is in the top 10 by mean |SHAP|
in >= 8 of 10 PVs, in all 5 seeds and in >= 80% of 50 school-cluster bootstrap replicates.
"""
import itertools

import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupShuffleSplit

from build_features import BLOCK_OF, FEATURES, LABELS
from modeling import PVS, RESULTS, SEED, WEIGHT, design, fit, load, xgb_model

rng = np.random.default_rng(SEED)
df = load()
X, w = design(df), df[WEIGHT].to_numpy()
sample = np.sort(rng.choice(len(df), size=12000, replace=False))  # SHAP evaluation sample
Xs, ws, cnt_s = X.iloc[sample], w[sample], df["CNT"].to_numpy()[sample]


def mean_abs_shap(model, rows=None):
    rows = sample if rows is None else rows
    sv = shap.TreeExplainer(model).shap_values(X.iloc[rows])
    imp = pd.Series(np.average(np.abs(sv), axis=0, weights=w[rows]), index=X.columns)
    return imp[FEATURES], sv


def top10(imp):
    return set(imp.sort_values(ascending=False).index[:10])


# 1) One model per plausible value
imp_pv, shap_pv1, country_imp = [], None, []
for pv in PVS:
    model = fit(xgb_model(), X, df[pv].to_numpy(), w)
    imp, sv = mean_abs_shap(model)
    imp_pv.append(imp.rename(pv))
    svf = pd.DataFrame(sv, columns=X.columns)[FEATURES]
    for c in np.unique(cnt_s):
        m = cnt_s == c
        country_imp.append(pd.Series(np.average(np.abs(svf[m]), axis=0, weights=ws[m]), index=FEATURES, name=(pv, c)))
    if pv == "PV1MATH":
        shap_pv1 = svf
        model_pv1 = model
    print(pv, "SHAP done", flush=True)
imp_pv = pd.concat(imp_pv, axis=1)

# 2) Seeds (PV1) and 3) school-cluster bootstrap (PV1)
y1 = df["PV1MATH"].to_numpy()
seed_tops = [top10(mean_abs_shap(fit(xgb_model(seed=s), X, y1, w))[0]) for s in range(5)]
schools = df["CNTSCHID"].unique()
rows_of_school = df.reset_index().set_index("CNTSCHID")["index"]
boot_tops = []
for b in range(50):
    pick = rng.choice(schools, size=len(schools), replace=True)
    idx = rows_of_school.loc[pick].to_numpy()
    m = fit(xgb_model(seed=b), X.iloc[idx], y1[idx], w[idx])
    boot_tops.append(top10(mean_abs_shap(m)[0]))
    if b % 10 == 9:
        print("bootstrap", b + 1, flush=True)

# 4) Permutation importance on held-out schools (PV1, 20% of schools)
tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED).split(X, groups=df["CNTSCHID"]))
m = fit(xgb_model(), X.iloc[tr], y1[tr], w[tr])
perm = permutation_importance(m, X.iloc[te], y1[te], sample_weight=w[te], scoring="r2", n_repeats=5,
                              random_state=SEED, n_jobs=1)
perm = pd.Series(perm.importances_mean, index=X.columns)[FEATURES]

# Importance table
tab = pd.DataFrame({
    "label": [LABELS[f] for f in FEATURES],
    "block": [BLOCK_OF[f] for f in FEATURES],
    "mean_abs_shap": imp_pv.mean(axis=1),
    "sd_across_pv": imp_pv.std(axis=1),
    "top10_pv_count": [sum(f in top10(imp_pv[c]) for c in imp_pv) for f in FEATURES],
    "top10_seed_count": [sum(f in t for t in seed_tops) for f in FEATURES],
    "top10_boot_share": [np.mean([f in t for t in boot_tops]) for f in FEATURES],
    "perm_importance_R2_drop": perm,
}, index=FEATURES)
tab["rank_shap"] = tab["mean_abs_shap"].rank(ascending=False).astype(int)
tab["rank_perm"] = tab["perm_importance_R2_drop"].rank(ascending=False).astype(int)
tab["robust_top10"] = (tab.top10_pv_count >= 8) & (tab.top10_seed_count == 5) & (tab.top10_boot_share >= 0.8)
tab = tab.sort_values("mean_abs_shap", ascending=False)
tab.to_csv(RESULTS / "table5_shap_importance.csv")
print(tab.round(3).to_string())
rho = spearmanr(tab["mean_abs_shap"], tab["perm_importance_R2_drop"]).statistic
print(f"\nSpearman(SHAP rank, permutation rank) = {rho:.3f}")

blocks = tab.groupby("block")["mean_abs_shap"].sum().sort_values(ascending=False)
(blocks / blocks.sum()).rename("share").to_csv(RESULTS / "table6_block_shares.csv")
print((blocks / blocks.sum()).round(3).to_string())

# Country rankings (RQ3)
ci = pd.concat(country_imp, axis=1)
ci.columns = pd.MultiIndex.from_tuples(ci.columns, names=["pv", "CNT"])
ci = ci.T.groupby(level="CNT").mean().T
ci.to_csv(RESULTS / "shap_by_country.csv")
cnts = list(ci.columns)
rho_mat = pd.DataFrame([[spearmanr(ci[a], ci[b]).statistic for b in cnts] for a in cnts], index=cnts, columns=cnts)
rho_mat.to_csv(RESULTS / "country_rank_spearman.csv")
off = rho_mat.where(~np.eye(len(cnts), dtype=bool)).stack()
print(f"\nCross-country Spearman of SHAP rankings: median {off.median():.3f}, min {off.min():.3f}, max {off.max():.3f}")

# Interactions (RQ4): PV1 model, 2000 students
inter_rows = sample[:2000]
iv = shap.TreeExplainer(model_pv1).shap_interaction_values(X.iloc[inter_rows])
names = list(X.columns)
fi = [names.index(f) for f in FEATURES]
pairs = []
for a, b in itertools.combinations(fi, 2):
    val = np.average(np.abs(iv[:, a, b]) * 2, weights=w[inter_rows])
    pairs.append({"var1": names[a], "var2": names[b], "mean_abs_interaction": val})
pairs = pd.DataFrame(pairs).sort_values("mean_abs_interaction", ascending=False)
pairs.head(20).to_csv(RESULTS / "table7_top_interactions.csv", index=False)
print(pairs.head(10).round(3).to_string(index=False))

# Keep PV1 SHAP sample for figures
out = shap_pv1.copy()
out.columns = ["shap_" + c for c in out.columns]
pd.concat([Xs[FEATURES].reset_index(drop=True), out, pd.DataFrame({"CNT": cnt_s, "w": ws})], axis=1) \
    .to_parquet(RESULTS / "shap_pv1_sample.parquet")
