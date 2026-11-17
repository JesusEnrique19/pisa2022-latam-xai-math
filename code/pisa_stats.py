"""PISA-correct estimation: plausible values (Rubin's rules) + Fay's BRR replicate weights.

PISA 2022 uses 80 replicate weights with Fay factor k = 0.5:
    sampling variance = 1 / (G * (1 - k)^2) * sum_r (theta_r - theta)^2 = (1/20) * sum_r (...)^2
Final variance across M plausible values:
    V = mean(sampling variances) + (1 + 1/M) * var(PV estimates, ddof=1)
"""
import numpy as np

N_REP = 80
FAY_K = 0.5
REP_WEIGHTS = [f"W_FSTURWT{i}" for i in range(1, N_REP + 1)]
FINAL_WEIGHT = "W_FSTUWT"


def pv_cols(domain, m=10):
    return [f"PV{i}{domain}" for i in range(1, m + 1)]


def brr_factor():
    return 1.0 / (N_REP * (1 - FAY_K) ** 2)


def combine(estimates, sampling_vars):
    """Rubin's rules: estimates and sampling variances, one per plausible value."""
    estimates = np.asarray(estimates, dtype=float)
    sampling_vars = np.asarray(sampling_vars, dtype=float)
    m = len(estimates)
    est = estimates.mean()
    imp_var = estimates.var(ddof=1) if m > 1 else 0.0
    total_var = sampling_vars.mean() + (1 + 1 / m) * imp_var
    return est, np.sqrt(total_var)


def estimate(df, stat_fn, pvs=None):
    """Generic PV x BRR estimator.

    stat_fn(df, weight_col, pv_col) -> float. If pvs is None the statistic does not
    depend on plausible values and pv_col is passed as None.
    """
    pvs = pvs or [None]
    ests, svars = [], []
    for pv in pvs:
        full = stat_fn(df, FINAL_WEIGHT, pv)
        reps = np.array([stat_fn(df, w, pv) for w in REP_WEIGHTS])
        ests.append(full)
        svars.append(brr_factor() * np.sum((reps - full) ** 2))
    return combine(ests, svars)


def weighted_mean(df, w, col):
    return np.average(df[col], weights=df[w])


def mean_score(df, domain):
    return estimate(df, weighted_mean, pv_cols(domain))
