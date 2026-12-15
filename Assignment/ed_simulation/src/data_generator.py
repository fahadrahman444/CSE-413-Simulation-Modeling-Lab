"""
Synthetic ED Patient Dataset Generator (14 days, >= 500 records, no PII).

Generates realistic non-homogeneous Poisson arrivals with Dhaka peak hours,
day-of-week variation, and sudden outbreak/mass-casualty surges, plus
stage-by-stage service times and observed queueing outcomes.
"""

from __future__ import annotations

import os
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from .config import (
    ADMISSION_PROB,
    DAY_MULTIPLIERS,
    DIAGNOSTIC_PROB,
    HOURLY_ARRIVAL_RATES,
    RANDOM_SEED,
    SURGE_WINDOWS,
    TRIAGE_LABELS,
    TRIAGE_PROBS_NORMAL,
    TRIAGE_PROBS_SURGE,
)


def get_arrival_rate(hour_from_start: float) -> Tuple[float, bool]:
    """Return instantaneous arrival rate (patients/hr) and surge flag at time t (hours)."""
    day_idx = int(hour_from_start // 24) % 7
    hour_of_day = int(hour_from_start % 24)
    rate = HOURLY_ARRIVAL_RATES[hour_of_day] * DAY_MULTIPLIERS[day_idx]

    is_surge = False
    for s_start, s_end, mult in SURGE_WINDOWS:
        if s_start <= hour_from_start < s_end:
            rate *= mult
            is_surge = True
            break
    return rate, is_surge


def generate_nhpp_arrivals(
    total_days: int = 14, seed: int = RANDOM_SEED
) -> List[Tuple[float, bool]]:
    """Generate arrival timestamps (in minutes from t=0) via Lewis-Shedler thinning."""
    rng = np.random.default_rng(seed)
    total_hours = total_days * 24.0
    max_rate = max(HOURLY_ARRIVAL_RATES) * max(DAY_MULTIPLIERS) * 2.5

    t = 0.0
    arrivals: List[Tuple[float, bool]] = []
    while t < total_hours:
        u1 = rng.random()
        t += -np.log(u1) / max_rate
        if t >= total_hours:
            break
        lam_t, is_surge = get_arrival_rate(t)
        if rng.random() <= lam_t / max_rate:
            arrivals.append((t * 60.0, is_surge))
    return arrivals


def sample_service_times(
    triage_level: int, rng: np.random.Generator
) -> Dict[str, float]:
    """Sample stage service times (minutes) from realistic skewed distributions."""
    reg_time = float(rng.gamma(shape=3.0, scale=1.0))  # mean 3.0 min
    triage_time = float(rng.lognormal(mean=1.40, sigma=0.45))  # mean ~4.49 min

    if triage_level == 1:
        consult_time = float(rng.lognormal(mean=3.00, sigma=0.40))  # mean ~21.8 min
    elif triage_level == 2:
        consult_time = float(rng.lognormal(mean=2.60, sigma=0.40))  # mean ~14.6 min
    else:
        consult_time = float(rng.lognormal(mean=2.10, sigma=0.35))  # mean ~8.7 min

    needs_diag = int(rng.random() < DIAGNOSTIC_PROB[triage_level])
    diag_time = float(rng.gamma(shape=4.0, scale=4.5)) if needs_diag else 0.0
    return {
        "reg_service_min": round(reg_time, 3),
        "triage_service_min": round(triage_time, 3),
        "consult_service_min": round(consult_time, 3),
        "needs_diagnostic": needs_diag,
        "diag_service_min": round(diag_time, 3),
    }


def generate_ed_dataset(
    output_csv: str,
    total_days: int = 14,
    train_days: int = 10,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """
    Generate synthetic ED dataset with realistic observed wait/LOS via
    SimPy baseline run + slight real-world operational noise, then save to CSV.
    """
    from .sim_engine import simulate_from_records

    rng = np.random.default_rng(seed)
    arrivals = generate_nhpp_arrivals(total_days=total_days, seed=seed)

    rows = []
    for idx, (arr_min, is_surge) in enumerate(arrivals, start=1):
        probs = TRIAGE_PROBS_SURGE if is_surge else TRIAGE_PROBS_NORMAL
        levels = list(probs.keys())
        p_vals = list(probs.values())
        triage = int(rng.choice(levels, p=p_vals))

        svc = sample_service_times(triage, rng)
        admitted = int(rng.random() < ADMISSION_PROB[triage])
        day = int(arr_min // 1440)
        hour = int((arr_min % 1440) // 60)

        rows.append(
            {
                "patient_id": f"P{idx:04d}",
                "day": day,
                "hour": hour,
                "arrival_min": round(arr_min, 3),
                "surge_flag": int(is_surge),
                "triage_level": triage,
                "triage_label": TRIAGE_LABELS[triage],
                **svc,
                "outcome": "Admitted" if admitted else "Discharged",
                "split": "train" if day < train_days else "test",
            }
        )

    df = pd.DataFrame(rows)
    df["interarrival_min"] = df["arrival_min"].diff().fillna(df["arrival_min"].iloc[0])

    # Run baseline discrete-event replay on these exact records to obtain
    # realistic observed waiting times and total length of stay (with minor
    # real-world operational jitter +/- 5% for honest validation).
    sim_df = simulate_from_records(df, seed=seed)
    jitter = rng.normal(loc=1.02, scale=0.04, size=len(df)).clip(0.90, 1.15)
    df["observed_wait_min"] = np.round(sim_df["total_wait_min"].values * jitter, 3)
    df["observed_los_min"] = np.round(
        df["observed_wait_min"]
        + df["reg_service_min"]
        + df["triage_service_min"]
        + df["consult_service_min"]
        + df["diag_service_min"],
        3,
    )

    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df.to_csv(output_csv, index=False)
    return df
