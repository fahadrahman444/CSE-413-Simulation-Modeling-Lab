"""
End-to-End Pipeline for MetroCare General Hospital (Dhaka) ED Simulation.

Executes FR-01 through FR-09 and NFR-01 through NFR-06 using Student ID seed 1071.
"""

from __future__ import annotations

import json
import os
import sys

# Ensure local package import works when invoked from any directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.analysis import compute_eda_summary, fit_all_distributions
from src.config import RANDOM_SEED
from src.data_generator import generate_ed_dataset
from src.experiments import (
    benchmark_10k_patients,
    run_all_scenarios,
    validate_against_heldout,
)
from src.math_model import compute_analytical_queue_model
from src.visualization import (
    plot_distributions_and_arrivals,
    plot_scenario_comparison,
    plot_validation_and_queues,
    plot_workflow_diagram,
)


def main() -> None:
    data_dir = os.path.join(BASE_DIR, "data")
    res_dir = os.path.join(BASE_DIR, "results")
    fig_dir = os.path.join(BASE_DIR, "figures")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(res_dir, exist_ok=True)
    os.makedirs(fig_dir, exist_ok=True)

    print("1. Generating 14-day synthetic ED dataset (seed=1071)...")
    csv_path = os.path.join(data_dir, "ed_patient_records.csv")
    df = generate_ed_dataset(csv_path, total_days=14, train_days=10, seed=RANDOM_SEED)
    train_df = df[df["split"] == "train"].copy()
    test_df = df[df["split"] == "test"].copy()
    print(f"   Total records: {len(df)} (Train: {len(train_df)}, Held-out Test: {len(test_df)})")

    print("2. Running FR-01 EDA and FR-02 distribution fitting & GOF tests...")
    eda_df = compute_eda_summary(df)
    eda_df.to_csv(os.path.join(res_dir, "eda_summary.csv"), index=False)

    fit_df, best_fits = fit_all_distributions(train_df)
    fit_df.to_csv(os.path.join(res_dir, "distribution_fits.csv"), index=False)

    print("3. Computing FR-03 mathematical queueing model (M/M/c & Priority M/G/c)...")
    math_res = compute_analytical_queue_model(train_df)
    math_res["stages"].to_csv(os.path.join(res_dir, "math_stages.csv"), index=False)
    math_res["priority_doctor"].to_csv(os.path.join(res_dir, "math_priority.csv"), index=False)

    print("4. Running FR-06 held-out validation (Days 10-13)...")
    val_res = validate_against_heldout(df, seed=RANDOM_SEED)
    val_summary = {
        k: v
        for k, v in val_res.items()
        if k not in ("obs_wait_arr", "sim_wait_arr", "queue_df")
    }
    with open(os.path.join(res_dir, "validation_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(val_summary, f, indent=2)
    print(f"   Held-out Wait: Obs={val_summary['obs_wait_mean']}m vs Sim={val_summary['sim_wait_mean']}m (KS p={val_summary['ks_wait_p']})")

    print("5. Running FR-05 & FR-07 Monte Carlo scenarios (100 replications each)...")
    scen_df, _ = run_all_scenarios(n_reps=100, duration_days=14, base_seed=RANDOM_SEED)
    scen_df.to_csv(os.path.join(res_dir, "scenario_comparison.csv"), index=False)
    print(scen_df[["Scenario", "Mean Wait (min)", "CI Half-Width (%)", "Triage 1 Wait", "Triage 3 Wait", "Total Cost (BDT/hr)"]].to_string(index=False))

    print("6. Running NFR-03 10,000-patient performance benchmark...")
    bench = benchmark_10k_patients(seed=RANDOM_SEED)
    with open(os.path.join(res_dir, "benchmark_10k.json"), "w", encoding="utf-8") as f:
        json.dump(bench, f, indent=2)
    print(f"   10,000 patients finished in {bench['wall_sec']}s (within 60s: {bench['within_60s']})")

    print("7. Generating FR-08 figures...")
    plot_workflow_diagram(os.path.join(fig_dir, "fig1_workflow_diagram.png"))
    plot_distributions_and_arrivals(df, best_fits, os.path.join(fig_dir, "fig2_distributions_fit.png"))
    plot_validation_and_queues(val_res, os.path.join(fig_dir, "fig3_validation_queues.png"))
    plot_scenario_comparison(scen_df, os.path.join(fig_dir, "fig4_scenario_comparison.png"))
    print("Done! All results and figures saved.")


if __name__ == "__main__":
    main()
