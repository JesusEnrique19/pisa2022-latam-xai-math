"""M0 inference: design-based weighted linear regression (10 PVs x 80 BRR replicates, Rubin's rules)
plus the between-school share of variance (ICC) from an empty random-intercept model.

Coefficients are in PISA points per 1 SD of the predictor (weighted SD). Missing values: mean imputation
plus missing-indicator dummies (indicators and country fixed effects are estimated but not reported).
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from build_features import BLOCK_OF, FEATURES, LABELS
from modeling import PVS, RESULTS, load
from pisa_stats import REP_WEIGHTS, brr_factor, combine

df = load()
w0 = df["S_W_FSTUWT"].to_numpy(float)

# Design matrix: standardized predictors, missing indicators, country dummies, intercept
X = df[FEATURES].astype(float)
miss = X.isna()
mu = X.apply(lambda c: np.average(c.dropna(), weights=w0[c.notna()]))
X = X.fillna(mu)
sd = np.sqrt(((X - mu) ** 2).mul(w0, axis=0).sum() / w0.sum())
Z = (X - mu) / sd
ind = miss.loc[:, miss.any()].astype(float).add_prefix("MISS_")
cnt = pd.get_dummies(df["CNT"], prefix="CNT", drop_first=True, dtype=float)
D = pd.concat([pd.Series(1.0, index=df.index, name="const"), Z, ind, cnt], axis=1)
A = D.to_numpy()


def wls(y, w):
    sw = np.sqrt(w)
    return np.linalg.lstsq(A * sw[:, None], y * sw, rcond=None)[0]


rep_w = [df["S_" + r].to_numpy(float) for r in REP_WEIGHTS]
est_pv, var_pv, r2_pv = [], [], []
for pv in PVS:
    y = df[pv].to_numpy(float)
    b = wls(y, w0)
    reps = np.array([wls(y, w) for w in rep_w])
    est_pv.append(b)
    var_pv.append(brr_factor() * ((reps - b) ** 2).sum(axis=0))
    yhat = A @ b
    r2_pv.append(1 - np.sum(w0 * (y - yhat) ** 2) / np.sum(w0 * (y - np.average(y, weights=w0)) ** 2))
    print(pv, "done")

est_pv, var_pv = np.array(est_pv), np.array(var_pv)
rows = []
for j, name in enumerate(D.columns):
    if name not in FEATURES:
        continue
    est, se = combine(est_pv[:, j], var_pv[:, j])
    rows.append({"variable": name, "label": LABELS[name], "block": BLOCK_OF[name],
                 "coef_per_SD": est, "se": se, "t": est / se})
coef = pd.DataFrame(rows).sort_values("coef_per_SD", key=abs, ascending=False)
coef.to_csv(RESULTS / "table2_linear_coefficients.csv", index=False)
print(coef.round(2).to_string(index=False))
print(f"\nIn-sample weighted R2 (mean over PVs): {np.mean(r2_pv):.3f}")

# ICC: empty random-intercept model by country (unweighted; descriptive only), averaged over PVs
icc = []
for cnt_code, g in df.groupby("CNT"):
    vals = []
    for pv in PVS[:5]:
        m = smf.mixedlm(f"{pv} ~ 1", g, groups=g["CNTSCHID"]).fit(reml=True)
        between = float(m.cov_re.iloc[0, 0])
        vals.append(between / (between + m.scale))
    icc.append({"CNT": cnt_code, "ICC": np.mean(vals)})
icc = pd.DataFrame(icc)
icc.to_csv(RESULTS / "table_icc_by_country.csv", index=False)
print(icc.round(3).to_string(index=False))
