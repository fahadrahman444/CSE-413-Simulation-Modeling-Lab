"""
FR-03: Mathematical Queueing Model (M/M/c Erlang-C & Non-Preemptive Priority M/G/c).

Formulates analytical steady-state queueing metrics (utilization, probability of
queueing, expected queue length L_q, expected wait W_q, and Little's Law L)
for each stage of MetroCare General Hospital ED.
"""

from __future__ import annotations

import math
from typing import Dict, List

import numpy as np
import pandas as pd

from .config import BASELINE_CONFIG, ResourceConfig


def erlang_c(lam: float, mu: float, c: int) -> Dict[str, float]:
    """
    Compute exact M/M/c (Erlang-C) steady-state performance metrics.
    lam: arrival rate (patients/min)
    mu: service rate per server (patients/min)
    c: number of parallel servers
    """
    rho = lam / (c * mu)
    if rho >= 1.0:
        return {
            "rho": rho,
            "P_wait": 1.0,
            "Lq": float("inf"),
            "Wq_min": float("inf"),
            "W_min": float("inf"),
            "L": float("inf"),
        }

    a = lam / mu  # offered load in Erlangs
    sum_terms = sum((a ** k) / math.factorial(k) for k in range(c))
    last_term = ((a ** c) / math.factorial(c)) * (1.0 / (1.0 - rho))
    p0 = 1.0 / (sum_terms + last_term)
    p_wait = last_term * p0

    lq = p_wait * (rho / (1.0 - rho))
    wq = lq / lam
    w = wq + (1.0 / mu)
    l_sys = lam * w
    return {
        "rho": rho,
        "P_wait": p_wait,
        "Lq": lq,
        "Wq_min": wq,
        "W_min": w,
        "L": l_sys,
    }


def priority_mgc_doctor_wait(
    train_df: pd.DataFrame, lam_total_per_min: float, c_doctors: int
) -> pd.DataFrame:
    """
    Non-preemptive priority M/G/c approximation (scaled Cobham / M/M/c hybrid)
    for Doctor Consultation across Triage Levels 1, 2, 3.
    """
    rows = []
    # Class arrival rates and service moments
    classes = [1, 2, 3]
    p_k = {k: float((train_df["triage_level"] == k).mean()) for k in classes}
    lam_k = {k: lam_total_per_min * p_k[k] for k in classes}
    s_mean = {}
    s_sec_moment = {}
    for k in classes:
        vals = train_df.loc[train_df["triage_level"] == k, "consult_service_min"].values
        s_mean[k] = float(np.mean(vals))
        s_sec_moment[k] = float(np.mean(vals ** 2))

    # Effective per-server utilization
    rho_k = {k: (lam_k[k] * s_mean[k]) / c_doctors for k in classes}
    rho_total = sum(rho_k.values())

    # Base M/M/c Erlang-C wait using aggregate service rate
    mean_s_agg = sum(p_k[k] * s_mean[k] for k in classes)
    mm_c = erlang_c(lam_total_per_min, 1.0 / mean_s_agg, c_doctors)

    # Cobham priority scaling factors relative to aggregate M/G/1 residual work
    # Wq_k = W0 / ((1 - sigma_{k-1}) * (1 - sigma_k)), normalized by Erlang-C ratio
    sigma = {0: 0.0}
    for k in classes:
        sigma[k] = sigma[k - 1] + rho_k[k]

    raw_weights = {
        k: 1.0 / ((1.0 - sigma[k - 1]) * (1.0 - sigma[k])) for k in classes
    }
    avg_weight = sum(p_k[k] * raw_weights[k] for k in classes)

    for k in classes:
        wq_k = mm_c["Wq_min"] * (raw_weights[k] / avg_weight)
        rows.append(
            {
                "Triage Level": k,
                "Share (%)": round(p_k[k] * 100.0, 1),
                "Arrival Rate (/hr)": round(lam_k[k] * 60.0, 3),
                "Mean Service (min)": round(s_mean[k], 2),
                "Class Util": round(rho_k[k], 3),
                "Priority Wq (min)": round(wq_k, 2),
                "Priority Lq": round(lam_k[k] * wq_k, 3),
            }
        )
    return pd.DataFrame(rows)


def compute_analytical_queue_model(
    train_df: pd.DataFrame, cfg: ResourceConfig = BASELINE_CONFIG
) -> Dict[str, pd.DataFrame]:
    """Build stage-by-stage M/M/c and priority M/G/c analytical tables."""
    # Mean arrival rate from training split
    total_train_min = float(train_df["arrival_min"].max() - train_df["arrival_min"].min())
    lam_per_min = (len(train_df) / total_train_min) * cfg.arrival_multiplier

    diag_frac = float(train_df["needs_diagnostic"].mean())
    diag_svc_vals = train_df.loc[train_df["diag_service_min"] > 0, "diag_service_min"]

    stages = [
        ("Registration", lam_per_min, 1.0 / float(train_df["reg_service_min"].mean()), cfg.n_reg_clerks),
        ("Triage", lam_per_min, 1.0 / float(train_df["triage_service_min"].mean()), cfg.n_triage_nurses),
        ("Doctor Consultation", lam_per_min, 1.0 / float(train_df["consult_service_min"].mean()), cfg.n_doctors),
        ("Diagnostics", lam_per_min * diag_frac, 1.0 / float(diag_svc_vals.mean()), cfg.n_diagnostics),
    ]

    stage_rows: List[Dict[str, object]] = []
    for name, lam, mu, c in stages:
        m = erlang_c(lam, mu, c)
        stage_rows.append(
            {
                "Stage": name,
                "Servers (c)": c,
                "Arrival (/hr)": round(lam * 60.0, 2),
                "Service Mean (min)": round(1.0 / mu, 2),
                "Utilization (rho)": round(m["rho"], 3),
                "P(Wait > 0)": round(m["P_wait"], 3),
                "Lq (patients)": round(m["Lq"], 3),
                "Wq (min)": round(m["Wq_min"], 2),
                "W_total (min)": round(m["W_min"], 2),
            }
        )

    stage_df = pd.DataFrame(stage_rows)
    prio_df = priority_mgc_doctor_wait(train_df, lam_per_min, cfg.n_doctors)
    return {"stages": stage_df, "priority_doctor": prio_df}
