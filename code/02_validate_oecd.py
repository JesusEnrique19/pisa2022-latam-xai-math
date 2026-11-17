"""Gate for phase 1: reproduce the OECD official country means (PISA 2022 Results Vol. I, Table I.1)."""
from pathlib import Path

import pandas as pd

from pisa_stats import FINAL_WEIGHT, REP_WEIGHTS, mean_score, pv_cols

ROOT = Path(__file__).resolve().parents[1]
DOMAINS = {"math": "MATH", "read": "READ", "scie": "SCIE"}

cols = ["CNT", FINAL_WEIGHT, *REP_WEIGHTS] + [c for d in DOMAINS.values() for c in pv_cols(d)]
stu = pd.read_parquet(ROOT / "data" / "processed" / "stu_latam.parquet", columns=cols)
bench = pd.read_csv(ROOT / "data" / "oecd_benchmark_table_I1.csv").set_index("CNT")

rows = []
for cnt, g in stu.groupby("CNT"):
    row = {"CNT": cnt, "n_students": len(g)}
    for key, dom in DOMAINS.items():
        est, se = mean_score(g, dom)
        row[f"{key}_est"], row[f"{key}_se"], row[f"{key}_oecd"] = round(est, 1), round(se, 2), bench.loc[cnt, key]
        row[f"{key}_diff"] = round(est - bench.loc[cnt, key], 1)
    rows.append(row)

res = pd.DataFrame(rows).sort_values("math_est", ascending=False)
out = ROOT / "results"
out.mkdir(exist_ok=True)
res.to_csv(out / "table0_oecd_reproduction.csv", index=False)
print(res.to_string(index=False))
max_diff = res[[f"{k}_diff" for k in DOMAINS]].abs().max().max()
print(f"\nMax |difference| vs OECD (rounded integers): {max_diff:.1f}  ->  {'PASS' if max_diff <= 0.5 else 'CHECK'}")
