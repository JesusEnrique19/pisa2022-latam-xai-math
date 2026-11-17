"""Build the analytic dataset defined in fase2_plan_analisis.md.

Output: data/processed/analytic.parquet  (12 countries; Costa Rica kept with flag for sensitivity)
"""
from pathlib import Path

import numpy as np
import pandas as pd

from build_features import FEATURES, SENSITIVITY_EXTRA
from pisa_stats import FINAL_WEIGHT, REP_WEIGHTS, pv_cols

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"


def build():
    stu_vars = [f for f in FEATURES if f not in ("FEMALE", "PRIVATE", "COMMSIZE", "SCHSIZE", "STRATIO",
                                                  "STAFFSHORT", "EDUSHORT", "SCH_ESCS")]
    cols = ["CNT", "CNTSCHID", "CNTSTUID", "ST004D01T", FINAL_WEIGHT, *REP_WEIGHTS,
            *pv_cols("MATH"), *stu_vars, *SENSITIVITY_EXTRA]
    stu = pd.read_parquet(PROC / "stu_latam.parquet", columns=cols)
    sch = pd.read_parquet(PROC / "sch_latam.parquet",
                          columns=["CNTSCHID", "PRIVATESCH", "SC001Q01TA", "SCHSIZE", "STRATIO", "STAFFSHORT", "EDUSHORT"])

    stu["FEMALE"] = (stu.pop("ST004D01T") == 1).astype("float32")
    sch["PRIVATE"] = sch.pop("PRIVATESCH").map({"private": 1.0, "public": 0.0})
    sch["COMMSIZE"] = sch.pop("SC001Q01TA")
    df = stu.merge(sch, on="CNTSCHID", how="left")

    # School mean ESCS (weighted, from student records)
    g = df.dropna(subset=["ESCS"]).groupby("CNTSCHID")
    sch_escs = g.apply(lambda x: np.average(x["ESCS"], weights=x[FINAL_WEIGHT]), include_groups=False)
    df["SCH_ESCS"] = df["CNTSCHID"].map(sch_escs)

    # Senate weights: every country sums to 5000; replicate weights get the same per-country factor
    assert df["CNTSTUID"].is_unique, "student IDs must be unique after the school merge"
    factor = 5000 / df.groupby("CNT")[FINAL_WEIGHT].transform("sum")
    senate = pd.DataFrame({"S_" + w: (df[w] * factor).astype("float32") for w in [FINAL_WEIGHT, *REP_WEIGHTS]})
    df = pd.concat([df, senate], axis=1)

    df.to_parquet(PROC / "analytic.parquet")
    main = df[df.CNT != "CRI"]
    print("analytic:", df.shape, "| main sample (no CRI):", len(main), "students,", main.CNTSCHID.nunique(), "schools")
    miss = main[FEATURES].isna().mean().sort_values(ascending=False)
    print("missing share (main):\n", (miss * 100).round(1).to_string())


if __name__ == "__main__":
    build()
