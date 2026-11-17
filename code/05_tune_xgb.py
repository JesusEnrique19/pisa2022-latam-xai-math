"""Light hyperparameter search for XGBoost (Optuna, 30 trials) on PV1MATH with 3-fold GroupKFold by school.
Uses only cross-validated training folds; the chosen parameters are then frozen for every later analysis.
"""
import json

import numpy as np
import optuna
from sklearn.model_selection import GroupKFold

from modeling import PARAMS_FILE, SEED, WEIGHT, design, fit, load, wr2, xgb_model

df = load()
X, y, w, groups = design(df), df["PV1MATH"].to_numpy(), df[WEIGHT].to_numpy(), df["CNTSCHID"].to_numpy()
folds = list(GroupKFold(n_splits=3).split(X, y, groups))


def objective(trial):
    params = dict(
        n_estimators=trial.suggest_int("n_estimators", 200, 1200, step=100),
        learning_rate=trial.suggest_float("learning_rate", 0.01, 0.15, log=True),
        max_depth=trial.suggest_int("max_depth", 3, 8),
        min_child_weight=trial.suggest_float("min_child_weight", 1, 100, log=True),
        subsample=trial.suggest_float("subsample", 0.6, 1.0),
        colsample_bytree=trial.suggest_float("colsample_bytree", 0.5, 1.0),
        reg_lambda=trial.suggest_float("reg_lambda", 0.1, 20, log=True),
    )
    scores = []
    for tr, te in folds:
        m = fit(xgb_model(**params), X.iloc[tr], y[tr], w[tr])
        scores.append(wr2(y[te], m.predict(X.iloc[te]), w[te]))
    return float(np.mean(scores))


if PARAMS_FILE.exists():
    PARAMS_FILE.unlink()
optuna.logging.set_verbosity(optuna.logging.WARNING)
study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED))
study.optimize(objective, n_trials=30)
PARAMS_FILE.write_text(json.dumps(study.best_params, indent=2))
print("best CV R2:", round(study.best_value, 4), study.best_params)
