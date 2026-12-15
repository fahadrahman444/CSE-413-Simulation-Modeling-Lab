"""
Configuration and cost assumptions for MetroCare General Hospital (Dhaka)
Emergency Department (ED) Simulation & Resource Planning System.

Student ID Seed: 1071 (last 4 digits of 0432320005101071)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

RANDOM_SEED: int = 1071

# Triage levels: 1 = Critical (Red), 2 = Urgent (Yellow), 3 = Non-Urgent (Green)
TRIAGE_LABELS: Dict[int, str] = {
    1: "Critical (Red)",
    2: "Urgent (Yellow)",
    3: "Non-Urgent (Green)",
}

TRIAGE_PROBS_NORMAL: Dict[int, float] = {1: 0.15, 2: 0.40, 3: 0.45}
TRIAGE_PROBS_SURGE: Dict[int, float] = {1: 0.25, 2: 0.45, 3: 0.30}

# Diagnostic routing probability by triage level
DIAGNOSTIC_PROB: Dict[int, float] = {1: 0.85, 2: 0.60, 3: 0.25}

# Hospital admission probability by triage level (otherwise discharged)
ADMISSION_PROB: Dict[int, float] = {1: 0.65, 2: 0.25, 3: 0.05}

# Hourly arrival rate profile (patients / hour) for a typical Dhaka ED
HOURLY_ARRIVAL_RATES: List[float] = [
    2.1, 1.8, 1.6, 1.5, 1.7, 2.2,  # 00:00 - 05:59 (Late night)
    3.0, 3.8, 4.3, 4.6, 4.8, 5.0,  # 06:00 - 11:59 (Morning rise)
    5.2, 5.4, 5.1, 5.0, 5.5, 6.0,  # 12:00 - 17:59 (Afternoon)
    6.4, 6.6, 6.2, 5.4, 4.0, 3.0,  # 18:00 - 23:59 (Evening peak & taper)
]

# Day-of-week multipliers (Day 0 = Monday ... Day 6 = Sunday; Fri/Sat busier in Dhaka)
DAY_MULTIPLIERS: List[float] = [1.00, 0.96, 0.98, 1.02, 1.10, 1.12, 1.04]

# Surge windows: (start_hour_from_t0, end_hour_from_t0, multiplier)
# Day 5 (Saturday) 14:00-22:00 -> hours 134 to 142 (in training split)
# Day 11 (Friday) 16:00-20:00 -> hours 280 to 284 (in held-out validation split)
SURGE_WINDOWS: List[Tuple[float, float, float]] = [
    (5 * 24 + 14, 5 * 24 + 22, 2.2),
    (11 * 24 + 16, 11 * 24 + 20, 2.0),
]

# Cost assumptions in BDT (Bangladeshi Taka) per hour / per day for Dhaka private/semi-public ED
COST_ASSUMPTIONS_BDT: Dict[str, float] = {
    "registration_clerk_per_hr": 250.0,   # ~2,000 BDT / 8-hr shift
    "triage_nurse_per_hr": 450.0,         # ~3,600 BDT / 8-hr shift
    "ed_doctor_per_hr": 1500.0,           # ~12,000 BDT / 8-hr shift
    "diagnostic_tech_per_hr": 600.0,      # Equipment + technician amortized hourly
    "ed_bed_per_hr": 180.0,               # Bed + monitoring overhead per hour
    "patient_wait_penalty_per_hr": 300.0, # Estimated clinical/satisfaction penalty per patient-hr
}


@dataclass
class ResourceConfig:
    """Scalable resource & triage configuration for ED scenarios."""

    name: str
    n_reg_clerks: int = 1
    n_triage_nurses: int = 1
    n_doctors: int = 2
    n_beds: int = 5
    n_diagnostics: int = 2
    arrival_multiplier: float = 1.0
    # Aging thresholds in minutes: (level_2_to_1_min, level_3_to_2_min)
    # None disables aging (strict static priority)
    aging_thresholds: Tuple[float, float] | None = (25.0, 45.0)
    # Fast-track doctor reserved or boosted triage rule flag
    fast_track_non_urgent: bool = False

    def hourly_operating_cost_bdt(self) -> float:
        """Compute total hourly staffing and bed operating cost in BDT."""
        c = COST_ASSUMPTIONS_BDT
        return (
            self.n_reg_clerks * c["registration_clerk_per_hr"]
            + self.n_triage_nurses * c["triage_nurse_per_hr"]
            + self.n_doctors * c["ed_doctor_per_hr"]
            + self.n_diagnostics * c["diagnostic_tech_per_hr"]
            + self.n_beds * c["ed_bed_per_hr"]
        )


BASELINE_CONFIG = ResourceConfig(name="Baseline")

SCENARIOS: List[ResourceConfig] = [
    BASELINE_CONFIG,
    ResourceConfig(
        name="30% Arrival Surge",
        arrival_multiplier=1.30,
    ),
    ResourceConfig(
        name="Surge + Added Staff & Beds",
        n_reg_clerks=2,
        n_triage_nurses=2,
        n_doctors=4,
        n_beds=9,
        n_diagnostics=3,
        arrival_multiplier=1.30,
    ),
    ResourceConfig(
        name="Surge + Aggressive Aging Triage",
        arrival_multiplier=1.30,
        aging_thresholds=(12.0, 20.0),
        fast_track_non_urgent=True,
    ),
    ResourceConfig(
        name="Recommended Balanced Plan (Surge)",
        n_doctors=3,
        n_beds=7,
        n_diagnostics=2,
        arrival_multiplier=1.30,
        aging_thresholds=(15.0, 30.0),
    ),
]
