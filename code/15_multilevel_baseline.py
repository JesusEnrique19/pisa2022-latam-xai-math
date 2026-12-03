"""R7 (fixed): multilevel linear baseline with a random school intercept, PV1, same school-grouped folds.

Predictions for unseen schools use the fixed part only (X_test @ beta), built with the same patsy design
as the training data. statsmodels' MixedLM has no sampling weights, so it is fitted unweighted and compared
with an unweighted single-level OLS on identical folds and design. R2 is reported unweighted and senate-weighted.
"""
import json
import warnings

import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

from build_features import FEATURES
from modeling import RESULTS, WEIGHT, load, wr2

warnings.filterwarnings("ignore")
df = load()
Z = StandardScaler().fit_transform(SimpleImputer(strategy="mean", add_indicator=True).fit_transform(df[FEATURES]))
cols = [f"z{i}" for i in range(Z.shape[1])]
D = pd.DataFrame(Z, columns=cols)
D["CNT"] = df["CNT"].to_numpy()
X = patsy.dmatrix(" + ".join(cols) + " + C(CNT)", D, return_type="dataframe").to_numpy()
# Drop exactly collinear columns (e.g. identical missingness indicators): MixedLM needs full column rank.
_, keep = np.unique(np.round(X, 8), axis=1, return_index=True)
X = X[:, np.sort(keep)]
q, r = np.linalg.qr(X)
X = X[:, np.abs(np.diag(r)) > 1e-8 * np.abs(np.diag(r)).max()]
print("design columns:", X.shape[1], "rank:", np.linalg.matrix_rank(X), flush=True)
y, g, w = df["PV1MATH"].to_numpy(), df["CNTSCHID"].to_numpy(), df[WEIGHT].to_numpy()
mu, sd = y.mean(), y.std()

folds = list(GroupKFold(n_splits=5).split(X, groups=g))
pm, po = np.empty(len(y)), np.empty(len(y))
icc_resid = []
for k, (tr, te) in enumerate(folds):
    ys = (y[tr] - mu) / sd
    mm = sm.MixedLM(ys, X[tr], groups=g[tr]).fit(reml=True)
    print("converged:", mm.converged, flush=True)
    beta = np.asarray(mm.fe_params)
    pm[te] = mu + sd * (X[te] @ beta)
    po[te] = X[te] @ np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
    icc_resid.append(float(np.asarray(mm.cov_re)[0, 0] / (np.asarray(mm.cov_re)[0, 0] + mm.scale)))
    print("fold", k, "done", flush=True)
ones = np.ones(len(y))
out = {"R2_multilevel_unweighted": wr2(y, pm, ones), "R2_ols_unweighted": wr2(y, po, ones),
       "R2_multilevel_senate_weighted": wr2(y, pm, w), "R2_ols_senate_weighted": wr2(y, po, w),
       "residual_ICC_mean": float(np.mean(icc_resid)), "corr_pred_multilevel_ols": float(np.corrcoef(pm, po)[0, 1])}
print(json.dumps(out, indent=1))
r = json.load(open(RESULTS / "robustness_review.json"))
r["R7"] = out
json.dump(r, open(RESULTS / "robustness_review.json", "w"), indent=1, default=float)
