"""Extract the 13 Latin American PISA 2022 participants from the OECD SPSS files.

Outputs (data/processed):
  stu_latam.parquet, sch_latam.parquet  - filtered student / school records
  codebook_stu.csv, codebook_sch.csv    - variable names and labels
"""
import zipfile
from pathlib import Path

import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
LATAM = ["ARG", "BRA", "CHL", "COL", "CRI", "DOM", "GTM", "MEX", "PAN", "PER", "PRY", "SLV", "URY"]


def unzip_sav(zip_name):
    with zipfile.ZipFile(RAW / zip_name) as z:
        sav = [n for n in z.namelist() if n.lower().endswith(".sav")][0]
        target = RAW / Path(sav).name
        if not target.exists():
            z.extract(sav, RAW)
            (RAW / sav).rename(target)
    return target


def extract(zip_name, out_name, codebook_name):
    sav = unzip_sav(zip_name)
    parts, meta = [], None
    for chunk, meta in pyreadstat.read_file_in_chunks(pyreadstat.read_sav, str(sav), chunksize=25000):
        parts.append(chunk[chunk["CNT"].isin(LATAM)])
    df = pd.concat(parts, ignore_index=True)
    # IDs have 7-8 digits: float32 would make them collide, so keep them as integers
    ids = [c for c in ("CNTSCHID", "CNTSTUID") if c in df]
    df[ids] = df[ids].astype("int64")
    num = df.select_dtypes("float64").columns
    df[num] = df[num].astype("float32")
    df.to_parquet(OUT / out_name)
    pd.DataFrame({"var": meta.column_names, "label": meta.column_labels}).to_csv(OUT / codebook_name, index=False)
    print(out_name, df.shape, df["CNT"].value_counts().sort_index().to_dict())


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    extract("SCH_QQQ_SPSS.zip", "sch_latam.parquet", "codebook_sch.csv")
    extract("STU_QQQ_SPSS.zip", "stu_latam.parquet", "codebook_stu.csv")
