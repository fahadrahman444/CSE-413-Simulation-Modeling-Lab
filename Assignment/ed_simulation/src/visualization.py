"""
FR-08: Visualization Module (Matplotlib).

Generates high-resolution figures:
  1. fig1_workflow_diagram.png      - MetroCare ED Patient Flow & Resource Diagram
  2. fig2_distributions_fit.png     - Observed arrivals & fitted service distributions
  3. fig3_validation_queues.png     - Held-out observed vs simulated wait & queue dynamics
  4. fig4_scenario_comparison.png   - Scenario wait times, triage equity & cost trade-off
"""

from __future__ import annotations

import os
from typing import Dict

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 9.5,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "figure.dpi": 220,
        "savefig.bbox": "tight",
    }
)


def plot_workflow_diagram(out_path: str) -> None:
    """Create a clean vector-like ED patient flow & priority queueing diagram."""
    fig, ax = plt.subplots(figsize=(10.5, 4.3))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 4.3)
    ax.axis("off")

    def box(x, y, w, h, title, sub, color="#F3F4F6", edge="#000000"):
        rect = mpatches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.08,rounding_size=0.12",
            facecolor=color,
            edgecolor=edge,
            linewidth=1.5,
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2,
            y + h * 0.63,
            title,
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#000000",
        )
        ax.text(
            x + w / 2,
            y + h * 0.28,
            sub,
            ha="center",
            va="center",
            fontsize=8.0,
            color="#222222",
        )

    def arrow(x1, y1, x2, y2, label=""):
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#000000"),
        )
        if label:
            ax.text(
                (x1 + x2) / 2,
                (y1 + y2) / 2 + 0.14,
                label,
                ha="center",
                va="bottom",
                fontsize=7.8,
                color="#000000",
                fontweight="bold",
            )

    box(0.2, 2.3, 1.5, 1.1, "Patient Arrival", "NHPP (Peak + Surge)\nSeed: 1071", "#FFFFFF", "#000000")
    box(2.1, 2.3, 1.5, 1.1, "Registration", "FIFO Queue\n1 Clerk", "#F2F2F2", "#000000")
    box(4.0, 2.3, 1.5, 1.1, "Triage", "FIFO Queue\n1 Nurse (L1/L2/L3)", "#F2F2F2", "#000000")
    box(6.0, 2.3, 1.9, 1.1, "ED Bed + Doctor", "Priority + Aging\n5 Beds, 2 Doctors", "#E5E5E5", "#000000")
    box(8.4, 2.3, 1.8, 1.1, "Diagnostics", "Priority + Aging\n2 Units (Lab/X-Ray)", "#E5E5E5", "#000000")

    box(6.0, 0.35, 1.9, 0.95, "Discharge / Admit", "Release ED Bed\nL1: 65% Admit", "#FFFFFF", "#000000")
    box(8.4, 0.35, 1.8, 0.95, "Anti-Starvation", "L3->L2 (>45m)\nL2->L1 (>25m)", "#D9D9D9", "#000000")

    arrow(1.75, 2.85, 2.05, 2.85)
    arrow(3.65, 2.85, 3.95, 2.85)
    arrow(5.55, 2.85, 5.95, 2.85)
    arrow(7.95, 2.85, 8.35, 2.85, "Needed")
    arrow(9.3, 2.25, 7.95, 0.85)
    arrow(6.95, 2.25, 6.95, 1.35, "No Diag")

    ax.set_title(
        "MetroCare General Hospital (Dhaka) — Emergency Department Simulation Workflow",
        pad=8,
    )
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)


def plot_distributions_and_arrivals(
    df: pd.DataFrame, best_fits: Dict[str, dict], out_path: str
) -> None:
    """Plot hourly arrival profile (normal vs surge) and fitted service distributions."""
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.2))

    # 1. Hourly Arrival Rate Profile
    ax = axes[0, 0]
    normal_df = df[df["surge_flag"] == 0]
    surge_df = df[df["surge_flag"] == 1]
    hr_counts = normal_df.groupby("hour").size() / 14.0
    ax.bar(hr_counts.index, hr_counts.values, color="#BDBDBD", edgecolor="#000000", linewidth=0.6, label="Normal Days (Avg/hr)")
    if len(surge_df) > 0:
        s_counts = surge_df.groupby("hour").size() / 2.0
        ax.scatter(s_counts.index, s_counts.values, color="#000000", marker="^", zorder=5, s=50, label="Surge Hours")
    ax.set_title("Hourly ED Arrival Profile (Peak & Surge)")
    ax.set_xlabel("Hour of Day (0–23)")
    ax.set_ylabel("Mean Arrivals / Hour")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(frameon=True, fontsize=8)

    # 2. Triage Service Time Fit
    ax = axes[0, 1]
    vals = df.loc[df["split"] == "train", "triage_service_min"].values
    ax.hist(vals, bins=25, density=True, color="#D9D9D9", edgecolor="#333333", alpha=0.85, label="Observed (Train)")
    x = np.linspace(0.2, np.percentile(vals, 99.5), 250)
    bf = best_fits["Triage Service"]
    dist = getattr(stats, bf["dist_name"])(*bf["params"])
    ax.plot(x, dist.pdf(x), color="#000000", lw=2.0, label=f"Best Fit: {bf['dist_name']} (p={bf['ks_p']:.2f})")
    ax.set_title("Triage Service Time Distribution")
    ax.set_xlabel("Service Time (min)")
    ax.set_ylabel("Density")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    # 3. Doctor Consultation Time by Triage Level
    ax = axes[1, 0]
    colors_bw = {1: "#222222", 2: "#777777", 3: "#CCCCCC"}
    hatches_bw = {1: "//", 2: "..", 3: ""}
    labels = {1: "L1 Critical", 2: "L2 Urgent", 3: "L3 Non-Urgent"}
    for lvl in [1, 2, 3]:
        sub = df.loc[(df["split"] == "train") & (df["triage_level"] == lvl), "consult_service_min"].values
        ax.hist(sub, bins=22, density=True, alpha=0.45, color=colors_bw[lvl], edgecolor="#000000", hatch=hatches_bw[lvl], label=f"{labels[lvl]} (mean {sub.mean():.1f}m)")
    ax.set_title("Doctor Consultation Time by Triage Level")
    ax.set_xlabel("Consultation Time (min)")
    ax.set_ylabel("Density")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    # 4. Diagnostic Service Time Fit
    ax = axes[1, 1]
    dvals = df.loc[(df["split"] == "train") & (df["diag_service_min"] > 0), "diag_service_min"].values
    ax.hist(dvals, bins=25, density=True, color="#D9D9D9", edgecolor="#333333", alpha=0.85, label="Observed (Train)")
    xd = np.linspace(0.5, np.percentile(dvals, 99.5), 250)
    bfd = best_fits["Diagnostic Service"]
    ddist = getattr(stats, bfd["dist_name"])(*bfd["params"])
    ax.plot(xd, ddist.pdf(xd), color="#000000", lw=2.0, linestyle="--", label=f"Best Fit: {bfd['dist_name']} (p={bfd['ks_p']:.2f})")
    ax.set_title("Diagnostic Service Time Distribution")
    ax.set_xlabel("Diagnostic Time (min)")
    ax.set_ylabel("Density")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_validation_and_queues(val_res: Dict, out_path: str) -> None:
    """Plot held-out observed vs simulated wait ECDF and 14-day queue lengths."""
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.1))

    # Left: Held-out ECDF comparison
    ax = axes[0]
    obs = np.sort(val_res["obs_wait_arr"])
    sim = np.sort(val_res["sim_wait_arr"])
    y_obs = np.arange(1, len(obs) + 1) / len(obs)
    y_sim = np.arange(1, len(sim) + 1) / len(sim)
    ax.plot(obs, y_obs, lw=2.0, color="#000000", label=f"Held-Out Observed (mean {val_res['obs_wait_mean']:.1f}m)")
    ax.plot(sim, y_sim, lw=2.0, linestyle="--", color="#555555", label=f"DES Simulated (mean {val_res['sim_wait_mean']:.1f}m)")
    ax.set_title(f"Held-Out Validation ECDF (K-S p={val_res['ks_wait_p']:.3f})")
    ax.set_xlabel("Total Waiting Time (min)")
    ax.set_ylabel("Cumulative Probability")
    ax.grid(alpha=0.35)
    ax.legend(fontsize=8.5)

    # Right: Queue length over 14 days
    ax = axes[1]
    q_df = val_res["queue_df"]
    days_x = q_df["time_min"].values / 1440.0
    ax.plot(days_x, q_df["q_bed"].values, lw=1.2, color="#000000", label="ED Bed Queue")
    ax.plot(days_x, q_df["q_doctor"].values, lw=1.1, linestyle="--", color="#666666", label="Doctor Queue")
    ax.axvspan(5 + 14 / 24, 5 + 22 / 24, color="#CCCCCC", alpha=0.55, label="Surge Window")
    ax.axvspan(11 + 16 / 24, 11 + 20 / 24, color="#CCCCCC", alpha=0.55)
    ax.axvline(10.0, color="#000000", linestyle=":", lw=1.5, label="Train/Test Split (Day 10)")
    ax.set_title("14-Day Queue Length Dynamics (Baseline)")
    ax.set_xlabel("Simulation Day")
    ax.set_ylabel("Patients Waiting in Queue")
    ax.grid(alpha=0.35)
    ax.legend(fontsize=8, loc="upper left")

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_scenario_comparison(scen_df: pd.DataFrame, out_path: str) -> None:
    """Plot scenario mean wait (with 95% CI), triage-level wait, and cost trade-off."""
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))

    short_names = [
        "Baseline",
        "30% Surge",
        "Surge +\nStaff/Beds",
        "Surge +\nAging Rule",
        "Recommended\nPlan",
    ]
    x = np.arange(len(scen_df))

    # Left: Wait time by triage level across scenarios
    ax = axes[0]
    w = 0.25
    ax.bar(x - w, scen_df["Triage 1 Wait"], width=w, color="#222222", edgecolor="#000000", label="L1 Critical")
    ax.bar(x, scen_df["Triage 2 Wait"], width=w, color="#888888", edgecolor="#000000", hatch="//", label="L2 Urgent")
    ax.bar(x + w, scen_df["Triage 3 Wait"], width=w, color="#E5E5E5", edgecolor="#000000", label="L3 Non-Urgent")
    ax.set_xticks(x)
    ax.set_xticklabels(short_names, fontsize=8.2)
    ax.set_ylabel("Mean Waiting Time (min)")
    ax.set_title("Waiting Time by Triage Level Across Scenarios")
    ax.grid(axis="y", alpha=0.35)
    ax.legend(fontsize=8)

    # Right: Cost vs Mean Wait Trade-Off
    ax = axes[1]
    op_cost = scen_df["Op Cost (BDT/hr)"].values
    wait_pen = scen_df["Wait Penalty (BDT/hr)"].values
    ax.bar(x, op_cost, color="#555555", edgecolor="#000000", label="Staff & Bed Operating Cost")
    ax.bar(x, wait_pen, bottom=op_cost, color="#E5E5E5", edgecolor="#000000", hatch="///", label="Patient Wait Penalty")
    ax.set_xticks(x)
    ax.set_xticklabels(short_names, fontsize=8.2)
    ax.set_ylabel("Economic Cost (BDT / hour)")
    ax.set_title("Hourly Operating vs. Waiting Cost Trade-Off")
    ax.grid(axis="y", alpha=0.35)
    ax.legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_architecture_diagram(out_path: str) -> None:
    """Create a clean system architecture block diagram for the ED simulation pipeline."""
    fig, ax = plt.subplots(figsize=(10.5, 4.0))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 4.0)
    ax.axis("off")

    def block(x, y, w, h, title, sub, fill="#F3F4F6", edge="#000000"):
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.07,rounding_size=0.10",
            facecolor=fill, edgecolor=edge, linewidth=1.4,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center",
                fontsize=9.0, fontweight="bold", color="#000000")
        ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center",
                fontsize=7.6, color="#222222")

    def arrow(x1, y1, x2, y2, label=""):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", lw=1.4, color="#000000"))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, label,
                    ha="center", va="bottom", fontsize=7.2, fontweight="bold")

    # Top row: Data & Modeling Pipeline
    block(0.25, 2.35, 2.15, 1.15, "1. NHPP Data Generator",
          "data_generator.py\nLewis-Shedler Thinning\nn = 1,488 (Seed 1071)", fill="#FFFFFF")
    block(2.90, 2.35, 2.20, 1.15, "2. Distribution Fitting",
          "analysis.py (Train Split)\nMLE + K-S & Chi-Square\nGamma / Lognormal / Weibull", fill="#F2F2F2")
    block(5.60, 2.35, 2.15, 1.15, "3. Analytical Queueing",
          "math_model.py\nM/M/c Erlang-C &\nCobham Priority M/G/c", fill="#F2F2F2")
    block(8.25, 2.35, 2.00, 1.15, "4. Config & Costs",
          "config.py\n6 Scenarios, Staff/Bed\n& BDT/hr Parameters", fill="#FFFFFF")

    # Bottom row: Simulation, Validation & Decision Support
    block(1.30, 0.45, 2.55, 1.15, "5. SimPy DES Engine",
          "sim_engine.py\nPriorityResource + Aging\nBed-Held Diagnostics", fill="#E8E8E8")
    block(4.35, 0.45, 2.55, 1.15, "6. Held-Out Validation",
          "experiments.py (Days 10-13)\n2-Sample K-S & Welch t-Test\n10k-Patient Benchmark", fill="#F2F2F2")
    block(7.40, 0.45, 2.85, 1.15, "7. Monte Carlo & Report",
          "experiments.py / generate_pdf.py\n100 Reps, 95% CI, Cost Trade-off\n& Decision Recommendations", fill="#FFFFFF")

    arrow(2.40, 2.92, 2.90, 2.92, "CSV")
    arrow(5.10, 2.92, 5.60, 2.92, "Params")
    arrow(7.75, 2.92, 8.25, 2.92)
    # Downward connectors to DES engine
    arrow(4.00, 2.35, 2.60, 1.60, "Fitted Dist.")
    arrow(9.25, 2.35, 3.85, 1.50, "Configs")
    # Bottom row flow
    arrow(3.85, 1.02, 4.35, 1.02, "Traces")
    arrow(6.90, 1.02, 7.40, 1.02, "Validated")

    ax.text(5.25, 3.80, "MetroCare ED Simulation & Decision Support System Architecture",
            ha="center", va="center", fontsize=11.0, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=240)
    plt.close(fig)


def render_equation_block(
    lines: list[str], out_path: str, width_in: float = 8.4, row_h: float = 0.42
) -> None:
    """Render crisp mathtext mathematical equations into a clean monochrome box."""
    height_in = max(0.85, 0.25 + len(lines) * row_h)
    fig, ax = plt.subplots(figsize=(width_in, height_in))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rect = mpatches.FancyBboxPatch(
        (0.01, 0.04), 0.98, 0.92,
        boxstyle="round,pad=0.01,rounding_size=0.02",
        facecolor="#F4F4F4", edgecolor="#555555", linewidth=0.9,
    )
    ax.add_patch(rect)

    n = len(lines)
    for idx, line in enumerate(lines):
        y = 1.0 - (idx + 0.62) / (n + 0.24)
        ax.text(0.035, y, line, ha="left", va="center", fontsize=10.2, color="#000000")

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
