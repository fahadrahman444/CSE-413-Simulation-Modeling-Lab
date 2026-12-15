"""
Verification and unit tests for MetroCare ED Simulation (NFR-03, NFR-04, FR-03, FR-04).
"""

import os
import sys

import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.config import BASELINE_CONFIG, RANDOM_SEED, ResourceConfig
from src.data_generator import generate_nhpp_arrivals
from src.math_model import erlang_c
from src.sim_engine import run_single_replication


def test_reproducibility_same_seed():
    """NFR-04: Same seed must produce identical simulation metrics."""
    r1 = run_single_replication(BASELINE_CONFIG, seed=RANDOM_SEED, duration_days=3)
    r2 = run_single_replication(BASELINE_CONFIG, seed=RANDOM_SEED, duration_days=3)
    assert r1["n_patients"] == r2["n_patients"]
    assert np.isclose(r1["mean_wait_min"], r2["mean_wait_min"])
    assert np.isclose(r1["mean_los_min"], r2["mean_los_min"])


def test_erlang_c_littles_law():
    """FR-03: Verify M/M/c Erlang-C satisfies Little's Law L = lambda * W."""
    lam = 0.08  # 4.8 patients/hr
    mu = 0.05   # 20 min mean service
    c = 3
    m = erlang_c(lam, mu, c)
    assert 0.0 < m["rho"] < 1.0
    assert np.isclose(m["L"], lam * m["W_min"], rtol=1e-6)
    assert np.isclose(m["Lq"], lam * m["Wq_min"], rtol=1e-6)


def test_priority_ordering():
    """FR-04: Critical (Level 1) patients must have shorter wait than Level 3."""
    res = run_single_replication(BASELINE_CONFIG, seed=RANDOM_SEED, duration_days=7)
    assert res["wait_triage_1_min"] <= res["wait_triage_2_min"] + 1.0
    assert res["wait_triage_1_min"] < res["wait_triage_3_min"]


def test_nhpp_dataset_constraints():
    """Verify arrival generator produces >= 500 records over 14 days with surges."""
    arr = generate_nhpp_arrivals(total_days=14, seed=RANDOM_SEED)
    assert len(arr) >= 500
    assert any(flag for _, flag in arr)


def test_10k_benchmark_under_60s():
    """NFR-03: 10,000-patient simulation run must complete within 60 seconds."""
    res = run_single_replication(
        BASELINE_CONFIG, seed=RANDOM_SEED, duration_days=150, max_patients=10000
    )
    assert res["n_patients"] == 10000
    assert res["wall_sec"] < 60.0
