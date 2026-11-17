"""Table 1 (sample by country) and Table A1 (predictor definitions, weighted descriptives, missingness)."""
import numpy as np
import pandas as pd

from build_features import BLOCK_OF, FEATURES, LABELS
from modeling import RESULTS, WEIGHT, load

df = load()
t0 = pd.read_csv(RESULTS / "table0_oecd_reproduction.csv").set_index("CNT")
icc = pd.read_csv(RESULTS / "table_icc_by_country.csv").set_index("CNT")


def wmean(x, w):
    m = x.notna()
    return np.average(x[m], weights=w[m]) if m.any() else np.nan


rows = []
for c, g in df.groupby("CNT"):
    w = g["W_FSTUWT"]
    rows.append({"CNT": c, "students": len(g), "schools": g.CNTSCHID.nunique(),
                 "math_mean": t0.loc[c, "math_est"], "math_se": t0.loc[c, "math_se"],
                 "ESCS": wmean(g.ESCS, w), "female_pct": 100 * wmean(g.FEMALE, w),
                 "paid_work_any_pct": 100 * wmean((g.WORKPAY > 0).where(g.WORKPAY.notna()), w),
                 "MATHEFF": wmean(g.MATHEFF, w), "ANXMAT": wmean(g.ANXMAT, w),
                 "ICC": icc.loc[c].iloc[0]})
t1 = pd.DataFrame(rows).round(2)
t1.to_csv(RESULTS / "table1_sample.csv", index=False)
print(t1.to_string(index=False))

w = df[WEIGHT]
a1 = pd.DataFrame({"label": [LABELS[f] for f in FEATURES], "block": [BLOCK_OF[f] for f in FEATURES],
                   "mean": [wmean(df[f], w) for f in FEATURES],
                   "sd": [np.sqrt(wmean((df[f] - wmean(df[f], w)) ** 2, w)) for f in FEATURES],
                   "missing_pct": [100 * df[f].isna().mean() for f in FEATURES]}, index=FEATURES).round(2)
a1.to_csv(RESULTS / "tableA1_predictors.csv")
print(a1.to_string())
