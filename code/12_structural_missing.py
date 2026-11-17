"""Robustness to structurally missing indices (questionnaire item not administered in a country).

GTM, PRY: MATHEF21 and COGACMCO not administered; SLV: MATHEFF not administered; PRY, SLV: PRIVATE (>90% missing).
In those cells SHAP reflects the 'missing' branch, not the construct. We (a) mask them in country comparisons,
(b) recompute the cross-country Spearman on the 30 common predictors, and (c) recompute the pooled PV1 ranking
excluding structurally-missing student-feature cells.
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from build_features import FEATURES
from modeling import RESULTS, load

df = load()
miss = df.groupby("CNT")[FEATURES].apply(lambda g: g.isna().mean())
structural = miss > 0.9
structural.stack()[lambda s: s].reset_index().iloc[:, :2].rename(columns={"level_1": "feature"}) \
    .to_csv(RESULTS / "structural_missing.csv", index=False)

# (b) cross-country Spearman on common predictors
ci = pd.read_csv(RESULTS / "shap_by_country.csv", index_col=0)
common = [f for f in FEATURES if not structural[f].any()]
cnts = list(ci.columns)
rho = pd.DataFrame([[spearmanr(ci.loc[common, a], ci.loc[common, b]).statistic for b in cnts] for a in cnts],
                   index=cnts, columns=cnts)
rho.to_csv(RESULTS / "country_rank_spearman_common.csv")
off = rho.where(~np.eye(len(cnts), dtype=bool)).stack()
print(f"Common predictors: {len(common)}; cross-country Spearman median {off.median():.3f}, "
      f"min {off.min():.3f}, max {off.max():.3f}")

# (c) pooled ranking without structurally-missing cells (PV1 sample)
sp = pd.read_parquet(RESULTS / "shap_pv1_sample.parquet")
imp_all, imp_mask = {}, {}
for f in FEATURES:
    s = sp["shap_" + f].abs()
    keep = ~sp.CNT.map(structural[f]).astype(bool)
    imp_all[f] = np.average(s, weights=sp.w)
    imp_mask[f] = np.average(s[keep], weights=sp.w[keep])
cmp_ = pd.DataFrame({"all": imp_all, "masked": imp_mask})
cmp_["rank_all"] = cmp_["all"].rank(ascending=False).astype(int)
cmp_["rank_masked"] = cmp_["masked"].rank(ascending=False).astype(int)
cmp_ = cmp_.sort_values("masked", ascending=False)
cmp_.round(3).to_csv(RESULTS / "structural_missing_ranking.csv")
print(cmp_.head(12).round(2).to_string())
print("Top-10 identical:", set(cmp_.index[:10]) == set(cmp_.sort_values("all", ascending=False).index[:10]))
