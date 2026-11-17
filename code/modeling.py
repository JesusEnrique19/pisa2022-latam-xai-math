"""Shared data loading, model factories and weighted metrics."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from build_features import FEATURES
from pisa_stats import pv_cols

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)
SEED = 20221
N_JOBS = 6
WEIGHT = "S_W_FSTUWT"
PVS = pv_cols("MATH")
PARAMS_FILE = RESULTS / "xgb_params.json"


def load(include_cri=False, extra=()):
    df = pd.read_parquet(ROOT / "data" / "processed" / "analytic.parquet")
    if not include_cri:
        df = df[df.CNT != "CRI"].reset_index(drop=True)
    return df


def design(df, features=FEATURES, country_dummies=True):
    X = df[list(features)].astype("float32")
    if country_dummies:
        X = pd.concat([X, pd.get_dummies(df["CNT"], prefix="CNT", drop_first=True, dtype="float32")], axis=1)
    return X


def linear_model():
    return make_pipeline(SimpleImputer(strategy="mean", add_indicator=True), StandardScaler(), LinearRegression())


def xgb_model(seed=SEED, **override):
    params = json.loads(PARAMS_FILE.read_text()) if PARAMS_FILE.exists() else {}
    params.update(override)
    base = dict(n_estimators=600, learning_rate=0.05, max_depth=5, subsample=0.8, colsample_bytree=0.8,
                min_child_weight=20, reg_lambda=1.0)
    base.update(params)
    return XGBRegressor(tree_method="hist", random_state=seed, n_jobs=N_JOBS, **base)


def lgbm_model(seed=SEED):
    return LGBMRegressor(n_estimators=600, learning_rate=0.05, num_leaves=31, min_child_samples=40,
                         subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed,
                         n_jobs=N_JOBS, verbose=-1)


def fit(model, X, y, w):
    if hasattr(model, "steps"):
        return model.fit(X, y, linearregression__sample_weight=w)
    return model.fit(X, y, sample_weight=w)


def wr2(y, yhat, w):
    ybar = np.average(y, weights=w)
    return 1 - np.sum(w * (y - yhat) ** 2) / np.sum(w * (y - ybar) ** 2)


def wrmse(y, yhat, w):
    return float(np.sqrt(np.average((y - yhat) ** 2, weights=w)))
