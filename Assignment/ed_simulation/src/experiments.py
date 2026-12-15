"""
FR-05, FR-06, FR-07 & NFR-02/NFR-03:
Monte Carlo Replications, Verification & Validation, Scenario Analysis,
and 10,000-Patient Performance Benchmark.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from .config import BASELINE_CONFIG, RANDOM_SEED, SCENARIOS, ResourceConfig
from .sim_engine import run_single_replication, simulate_from_records


def mean_ci95(values: np.ndarray) -> Tuple[float, float, float]:
    """Return (mean, 95% CI half-width, half-width % of mean)."""
    n = len(values)
    m = float(np.mean(values))
    if n < 2:
        return m, 0.0, 0.0
    se = float(np.std(values, ddof=1) / np.sqrt(n))
    t_crit = float(stats.t.ppf(0.975, df=n - 1))
    hw = t_crit * se
    hw_pct = (hw / m * 100.0) if m > 0 else 0.0
    return m, hw, hw_pct


def run_monte_carlo_scenario(
    cfg: ResourceConfig,
    n_reps: int = 30,
    duration_days: int = 14,
    base_seed: int = RANDOM_SEED,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Run n_reps independent replications for a given scenario and compute 95% CIs."""
    rep_rows = []
    sample_queues = None
    for r in range(n_reps):
        res = run_single_replication(
            cfg=cfg,
            seed=base_seed + r,
            duration_days=duration_days,
            record_queues=(r == 0),
        )
        if r == 0:
            sample_queues = res.pop("queue_df", None)
            res.pop("records_df", None)
        rep_rows.append(res)

    rep_df = pd.DataFrame(rep_rows)

    w_mean, w_hw, w_pct = mean_ci95(rep_df["mean_wait_min"].values)
    los_mean, los_hw, _ = mean_ci95(rep_df["mean_los_min"].values)
    w1_mean, w1_hw, _ = mean_ci95(rep_df["wait_triage_1_min"].values)
    w2_mean, w2_hw, _ = mean_ci95(rep_df["wait_triage_2_min"].values)
    w3_mean, w3_hw, _ = mean_ci95(rep_df["wait_triage_3_min"].values)

    summary = {
        "Scenario": cfg.name,
        "Replications": n_reps,
        "Mean Patients": round(float(rep_df["n_patients"].mean()), 1),
        "Mean Wait (min)": round(w_mean, 2),
        "Wait 95% CI (+/-)": round(w_hw, 2),
        "CI Half-Width (%)": round(w_pct, 2),
        "P95 Wait (min)": round(float(rep_df["p95_wait_min"].mean()), 2),
        "Max Wait (min)": round(float(rep_df["max_wait_min"].mean()), 2),
        "Mean LOS (min)": round(los_mean, 2),
        "LOS 95% CI (+/-)": round(los_hw, 2),
        "Triage 1 Wait": round(w1_mean, 2),
        "Triage 2 Wait": round(w2_mean, 2),
        "Triage 3 Wait": round(w3_mean, 2),
        "Doctor Util (%)": round(float(rep_df["util_doctor"].mean() * 100), 1),
        "Bed Util (%)": round(float(rep_df["util_bed"].mean() * 100), 1),
        "Diag Util (%)": round(float(rep_df["util_diag"].mean() * 100), 1),
        "Op Cost (BDT/hr)": round(float(rep_df["op_cost_bdt_hr"].mean()), 0),
        "Wait Penalty (BDT/hr)": round(float(rep_df["wait_penalty_bdt_hr"].mean()), 0),
        "Total Cost (BDT/hr)": round(float(rep_df["total_cost_bdt_hr"].mean()), 0),
        "sample_queues": sample_queues,
    }
    return rep_df, summary


def run_all_scenarios(
    n_reps: int = 30, duration_days: int = 14, base_seed: int = RANDOM_SEED
) -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame]]:
    """Run all configured scenarios (FR-07) and return summary + queue traces."""
    summaries = []
    queues: Dict[str, pd.DataFrame] = {}
    for cfg in SCENARIOS:
        _, summ = run_monte_carlo_scenario(
            cfg, n_reps=n_reps, duration_days=duration_days, base_seed=base_seed
        )
        q_df = summ.pop("sample_queues")
        if q_df is not None:
            queues[cfg.name] = q_df
        summaries.append(summ)
    return pd.DataFrame(summaries), queues


def validate_against_heldout(
    full_df: pd.DataFrame, cfg: ResourceConfig = BASELINE_CONFIG, seed: int = RANDOM_SEED
) -> Dict[str, Any]:
    """
    FR-06 & NFR-01: Validate simulation on held-out test split (Days 10-13)
    using two-sample K-S test and two-sample t-test on waiting times & LOS.
    """
    # Replay full 14-day records so queue state at Day 10 boundary is warm and realistic
    sim_all = simulate_from_records(full_df, cfg=cfg, seed=seed, record_queues=True)
    test_mask = (full_df["split"] == "test").values

    obs_wait = full_df.loc[test_mask, "observed_wait_min"].values
    sim_wait = sim_all.loc[test_mask, "total_wait_min"].values

    obs_los = full_df.loc[test_mask, "observed_los_min"].values
    sim_los = sim_all.loc[test_mask, "total_los_min"].values

    ks_wait_stat, ks_wait_p = stats.ks_2samp(obs_wait, sim_wait)
    t_wait_stat, t_wait_p = stats.ttest_ind(obs_wait, sim_wait, equal_var=False)

    ks_los_stat, ks_los_p = stats.ks_2samp(obs_los, sim_los)
    t_los_stat, t_los_p = stats.ttest_ind(obs_los, sim_los, equal_var=False)

    return {
        "n_test": int(test_mask.sum()),
        "obs_wait_mean": round(float(np.mean(obs_wait)), 2),
        "sim_wait_mean": round(float(np.mean(sim_wait)), 2),
        "wait_rel_error_pct": round(
            abs(float(np.mean(sim_wait)) - float(np.mean(obs_wait)))
            / max(float(np.mean(obs_wait)), 1e-6)
            * 100.0,
            2,
        ),
        "ks_wait_stat": round(float(ks_wait_stat), 4),
        "ks_wait_p": round(float(ks_wait_p), 4),
        "t_wait_stat": round(float(t_wait_stat), 4),
        "t_wait_p": round(float(t_wait_p), 4),
        "obs_los_mean": round(float(np.mean(obs_los)), 2),
        "sim_los_mean": round(float(np.mean(sim_los)), 2),
        "ks_los_stat": round(float(ks_los_stat), 4),
        "ks_los_p": round(float(ks_los_p), 4),
        "t_los_stat": round(float(t_los_stat), 4),
        "t_los_p": round(float(t_los_p), 4),
        "obs_wait_arr": obs_wait,
        "sim_wait_arr": sim_wait,
        "queue_df": sim_all.attrs.get("queue_df"),
    }


def benchmark_10k_patients(seed: int = RANDOM_SEED) -> Dict[str, Any]:
    """NFR-03: Verify 10,000-patient DES run finishes within 60 seconds."""
    res = run_single_replication(
        cfg=BASELINE_CONFIG,
        seed=seed,
        duration_days=150,
        max_patients=10000,
        record_queues=False,
    )
    return {
        "n_patients": res["n_patients"],
        "wall_sec": round(res["wall_sec"], 3),
        "within_60s": res["wall_sec"] < 60.0,
    }
