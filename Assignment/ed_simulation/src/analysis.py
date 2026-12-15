"""
FR-01 & FR-02: Patient Data Analysis and Probability Distribution Modeling.

Performs descriptive statistical analysis and fits/tests candidate distributions
(Exponential, Gamma, Lognormal, Weibull) using both Kolmogorov-Smirnov (K-S)
and Chi-Square goodness-of-fit tests on the training split.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats


def compute_eda_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compute descriptive statistics for key numerical ED variables (FR-01)."""
    cols = [
        ("interarrival_min", "Interarrival Time (min)"),
        ("reg_service_min", "Registration Service (min)"),
        ("triage_service_min", "Triage Service (min)"),
        ("consult_service_min", "Doctor Consult Service (min)"),
        ("diag_service_min", "Diagnostic Service (min, >0)"),
        ("observed_wait_min", "Observed Total Wait (min)"),
        ("observed_los_min", "Observed Total LOS (min)"),
    ]
    rows = []
    for col, label in cols:
        s = df[col]
        if col == "diag_service_min":
            s = s[s > 0]
        rows.append(
            {
                "Metric": label,
                "Count": int(len(s)),
                "Mean": round(float(s.mean()), 2),
                "Std Dev": round(float(s.std()), 2),
                "Median": round(float(s.median()), 2),
                "IQR": round(float(s.quantile(0.75) - s.quantile(0.25)), 2),
                "P95": round(float(s.quantile(0.95)), 2),
                "Skewness": round(float(s.skew()), 2),
            }
        )
    return pd.DataFrame(rows)


def _fit_and_test_single(
    data: np.ndarray, dist_name: str, n_bins: int = 12
) -> Dict[str, Any]:
    """Fit a SciPy continuous distribution (floc=0) and run K-S & Chi-square GOF."""
    data = np.asarray(data, dtype=float)
    data = data[data > 0]
    n = len(data)

    if dist_name == "expon":
        params = stats.expon.fit(data, floc=0)
        dist = stats.expon(*params)
        param_str = f"scale={params[1]:.3f}"
        ddof = 1
    elif dist_name == "gamma":
        params = stats.gamma.fit(data, floc=0)
        dist = stats.gamma(*params)
        param_str = f"a={params[0]:.3f}, scale={params[2]:.3f}"
        ddof = 2
    elif dist_name == "lognorm":
        params = stats.lognorm.fit(data, floc=0)
        dist = stats.lognorm(*params)
        param_str = f"s={params[0]:.3f}, scale={params[2]:.3f}"
        ddof = 2
    elif dist_name == "weibull_min":
        params = stats.weibull_min.fit(data, floc=0)
        dist = stats.weibull_min(*params)
        param_str = f"c={params[0]:.3f}, scale={params[2]:.3f}"
        ddof = 2
    else:
        raise ValueError(f"Unsupported distribution: {dist_name}")

    # Kolmogorov-Smirnov test
    ks_stat, ks_p = stats.kstest(data, dist.cdf)

    # Chi-Square test using quantile bins so expected counts >= 5
    quantiles = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.quantile(data, quantiles)
    edges[0] = 0.0
    edges[-1] = np.inf
    # Ensure strictly increasing edges
    edges = np.unique(edges)
    obs_freq, _ = np.histogram(data, bins=edges)
    cdf_vals = dist.cdf(edges)
    exp_freq = np.diff(cdf_vals) * n
    # Normalize expected sum to match observed sum (standard SciPy requirement)
    exp_freq = exp_freq * (obs_freq.sum() / max(exp_freq.sum(), 1e-9))

    # Merge any tail bins with expected < 5 if needed
    valid = exp_freq > 1e-6
    obs_freq = obs_freq[valid]
    exp_freq = exp_freq[valid]
    k_bins = len(obs_freq)
    eff_ddof = min(ddof, max(0, k_bins - 2))
    chi2_stat, chi2_p = stats.chisquare(obs_freq, f_exp=exp_freq, ddof=eff_ddof)

    # AIC for model selection comparison
    ll = float(np.sum(dist.logpdf(data)))
    aic = 2 * ddof - 2 * ll

    return {
        "dist_name": dist_name,
        "params": params,
        "param_str": param_str,
        "ks_stat": round(float(ks_stat), 4),
        "ks_p": round(float(ks_p), 4),
        "chi2_stat": round(float(chi2_stat), 2),
        "chi2_p": round(float(chi2_p), 4),
        "aic": round(aic, 1),
    }


def fit_all_distributions(train_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Fit candidate distributions on the training split for arrivals and all service
    stages, returning a summary table and best-fit parameter dictionary.
    """
    targets = [
        ("Interarrival (train)", train_df["interarrival_min"].values, ["expon", "gamma", "weibull_min"]),
        ("Registration Service", train_df["reg_service_min"].values, ["expon", "gamma", "lognorm"]),
        ("Triage Service", train_df["triage_service_min"].values, ["expon", "gamma", "lognorm"]),
        ("Consult (Level 1)", train_df.loc[train_df["triage_level"] == 1, "consult_service_min"].values, ["expon", "gamma", "lognorm"]),
        ("Consult (Level 2)", train_df.loc[train_df["triage_level"] == 2, "consult_service_min"].values, ["expon", "gamma", "lognorm"]),
        ("Consult (Level 3)", train_df.loc[train_df["triage_level"] == 3, "consult_service_min"].values, ["expon", "gamma", "lognorm"]),
        ("Diagnostic Service", train_df.loc[train_df["diag_service_min"] > 0, "diag_service_min"].values, ["expon", "gamma", "lognorm"]),
    ]

    all_rows: List[Dict[str, Any]] = []
    best_fits: Dict[str, Any] = {}

    for variable_label, values, candidates in targets:
        var_results = []
        for dist_name in candidates:
            res = _fit_and_test_single(values, dist_name)
            res["Variable"] = variable_label
            var_results.append(res)
            all_rows.append(
                {
                    "Variable": variable_label,
                    "Distribution": dist_name,
                    "Parameters": res["param_str"],
                    "KS Stat": res["ks_stat"],
                    "KS p-val": res["ks_p"],
                    "Chi2 Stat": res["chi2_stat"],
                    "Chi2 p-val": res["chi2_p"],
                    "AIC": res["aic"],
                }
            )
        # Select best fit by lowest AIC (and highest p-value tie-breaker)
        best = min(var_results, key=lambda r: r["aic"])
        best_fits[variable_label] = best

    summary_df = pd.DataFrame(all_rows)
    return summary_df, best_fits
