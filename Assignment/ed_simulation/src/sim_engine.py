"""
Discrete-Event Simulation (DES) Engine using SimPy for MetroCare General Hospital ED.

Models:
  Arrival -> Registration (FIFO) -> Triage (FIFO) -> ED Bed + Doctor Consultation
  (Priority with Aging) -> Diagnostic Tests (Priority, optional) -> Discharge/Admission.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import simpy

from .config import (
    ADMISSION_PROB,
    BASELINE_CONFIG,
    COST_ASSUMPTIONS_BDT,
    DAY_MULTIPLIERS,
    DIAGNOSTIC_PROB,
    HOURLY_ARRIVAL_RATES,
    RANDOM_SEED,
    SURGE_WINDOWS,
    TRIAGE_PROBS_NORMAL,
    TRIAGE_PROBS_SURGE,
    ResourceConfig,
)


def _request_with_aging(
    env: simpy.Environment,
    resource: simpy.PriorityResource,
    base_priority: int,
    aging_thresholds: Optional[Tuple[float, float]],
):
    """
    Generator yielding an acquired PriorityResource request.
    Uses sub-tier priorities (1.0 < 1.5 < 1.8 < 2.0 < 2.5 < 3.0) so aged
    Level 2/3 patients jump ahead of fresh non-critical arrivals to prevent
    starvation, while Critical (1.0) patients always retain strict top priority.
    """
    prio = float(base_priority)
    if aging_thresholds is None or base_priority == 1:
        req = resource.request(priority=prio)
        yield req
        return req

    t2, t3 = aging_thresholds
    threshold = t3 if base_priority == 3 else t2
    req = resource.request(priority=prio)
    result = yield req | env.timeout(threshold)
    if req in result:
        return req

    # First escalation: L3 (3.0) -> 2.5, L2 (2.0) -> 1.5
    req.cancel()
    escalated_1 = 2.5 if base_priority == 3 else 1.5
    if base_priority == 2:
        req2 = resource.request(priority=escalated_1)
        yield req2
        return req2

    # Level 3 at 2.5 can escalate once more to 1.8 after t2
    req2 = resource.request(priority=escalated_1)
    result2 = yield req2 | env.timeout(t2)
    if req2 in result2:
        return req2
    req2.cancel()
    req3 = resource.request(priority=1.8)
    yield req3
    return req3


class EDEnvironment:
    """Encapsulates SimPy resources and per-patient / queue telemetry."""

    def __init__(self, env: simpy.Environment, cfg: ResourceConfig) -> None:
        self.env = env
        self.cfg = cfg
        self.reg_clerks = simpy.Resource(env, capacity=cfg.n_reg_clerks)
        self.triage_nurses = simpy.Resource(env, capacity=cfg.n_triage_nurses)
        self.beds = simpy.PriorityResource(env, capacity=cfg.n_beds)
        self.doctors = simpy.PriorityResource(env, capacity=cfg.n_doctors)
        self.diagnostics = simpy.PriorityResource(env, capacity=cfg.n_diagnostics)

        self.records: List[Dict[str, Any]] = []
        self.queue_samples: List[Dict[str, Any]] = []
        self.busy_time: Dict[str, float] = {
            "reg": 0.0,
            "triage": 0.0,
            "doctor": 0.0,
            "bed": 0.0,
            "diag": 0.0,
        }

    def sample_queues(self, interval_min: float = 30.0, until_min: float = 20160.0):
        """Periodically record queue lengths for time-series visualization."""
        while self.env.now <= until_min:
            self.queue_samples.append(
                {
                    "time_min": self.env.now,
                    "hour": self.env.now / 60.0,
                    "q_reg": len(self.reg_clerks.queue),
                    "q_triage": len(self.triage_nurses.queue),
                    "q_bed": len(self.beds.queue),
                    "q_doctor": len(self.doctors.queue),
                    "q_diag": len(self.diagnostics.queue),
                    "total_queue": (
                        len(self.reg_clerks.queue)
                        + len(self.triage_nurses.queue)
                        + len(self.beds.queue)
                        + len(self.doctors.queue)
                        + len(self.diagnostics.queue)
                    ),
                }
            )
            yield self.env.timeout(interval_min)

    def patient_process(
        self,
        patient_id: str,
        triage: int,
        reg_svc: float,
        triage_svc: float,
        consult_svc: float,
        needs_diag: int,
        diag_svc: float,
    ):
        arr_t = self.env.now

        # Effective priority for non-urgent fast-track rule if enabled
        eff_prio = triage
        if self.cfg.fast_track_non_urgent and triage == 3 and not needs_diag:
            eff_prio = 2

        # 1. Registration (FIFO)
        t0 = self.env.now
        with self.reg_clerks.request() as req:
            yield req
            w_reg = self.env.now - t0
            yield self.env.timeout(reg_svc)
            self.busy_time["reg"] += reg_svc

        # 2. Triage (FIFO)
        t0 = self.env.now
        with self.triage_nurses.request() as req:
            yield req
            w_triage = self.env.now - t0
            yield self.env.timeout(triage_svc)
            self.busy_time["triage"] += triage_svc

        # 3. Acquire ED Bed (Priority + Aging)
        t0 = self.env.now
        bed_req = yield from _request_with_aging(
            self.env, self.beds, eff_prio, self.cfg.aging_thresholds
        )
        w_bed = self.env.now - t0
        bed_start = self.env.now

        # 4. Doctor Consultation (Priority + Aging)
        t0 = self.env.now
        doc_req = yield from _request_with_aging(
            self.env, self.doctors, eff_prio, self.cfg.aging_thresholds
        )
        w_doc = self.env.now - t0
        yield self.env.timeout(consult_svc)
        self.busy_time["doctor"] += consult_svc
        self.doctors.release(doc_req)

        # 5. Diagnostic Tests (optional, Priority + Aging)
        w_diag = 0.0
        if needs_diag and diag_svc > 0:
            t0 = self.env.now
            diag_req = yield from _request_with_aging(
                self.env, self.diagnostics, eff_prio, self.cfg.aging_thresholds
            )
            w_diag = self.env.now - t0
            yield self.env.timeout(diag_svc)
            self.busy_time["diag"] += diag_svc
            self.diagnostics.release(diag_req)

        # Release ED Bed upon discharge/admission
        self.busy_time["bed"] += self.env.now - bed_start
        self.beds.release(bed_req)

        dep_t = self.env.now
        total_wait = w_reg + w_triage + w_bed + w_doc + w_diag
        self.records.append(
            {
                "patient_id": patient_id,
                "triage_level": triage,
                "arrival_min": arr_t,
                "departure_min": dep_t,
                "wait_reg_min": w_reg,
                "wait_triage_min": w_triage,
                "wait_bed_min": w_bed,
                "wait_doctor_min": w_doc,
                "wait_diag_min": w_diag,
                "total_wait_min": total_wait,
                "total_los_min": dep_t - arr_t,
            }
        )


def simulate_from_records(
    df: pd.DataFrame,
    cfg: ResourceConfig = BASELINE_CONFIG,
    seed: int = RANDOM_SEED,
    record_queues: bool = False,
) -> pd.DataFrame:
    """Replay exact arrival and service-time records from a DataFrame."""
    env = simpy.Environment()
    ed = EDEnvironment(env, cfg)

    if record_queues:
        max_t = float(df["arrival_min"].max()) + 120.0
        env.process(ed.sample_queues(interval_min=30.0, until_min=max_t))

    def feeder():
        prev_t = 0.0
        for row in df.itertuples(index=False):
            dt = max(0.0, float(row.arrival_min) - prev_t)
            if dt > 0:
                yield env.timeout(dt)
            prev_t = float(row.arrival_min)
            env.process(
                ed.patient_process(
                    patient_id=str(row.patient_id),
                    triage=int(row.triage_level),
                    reg_svc=float(row.reg_service_min),
                    triage_svc=float(row.triage_service_min),
                    consult_svc=float(row.consult_service_min),
                    needs_diag=int(row.needs_diagnostic),
                    diag_svc=float(row.diag_service_min),
                )
            )

    env.process(feeder())
    env.run()
    res = pd.DataFrame(ed.records).sort_values("arrival_min").reset_index(drop=True)
    if record_queues:
        res.attrs["queue_df"] = pd.DataFrame(ed.queue_samples)
    return res


def _instant_rate(hour_from_start: float, mult: float) -> Tuple[float, bool]:
    day_idx = int(hour_from_start // 24) % 7
    hour_of_day = int(hour_from_start % 24)
    rate = HOURLY_ARRIVAL_RATES[hour_of_day] * DAY_MULTIPLIERS[day_idx] * mult
    is_surge = False
    for s_start, s_end, s_mult in SURGE_WINDOWS:
        if s_start <= hour_from_start < s_end:
            rate *= s_mult
            is_surge = True
            break
    return rate, is_surge


def run_single_replication(
    cfg: ResourceConfig,
    seed: int,
    duration_days: int = 14,
    max_patients: Optional[int] = None,
    record_queues: bool = False,
) -> Dict[str, Any]:
    """Run one independent stochastic DES replication and return summary KPIs."""
    rng = np.random.default_rng(seed)
    env = simpy.Environment()
    ed = EDEnvironment(env, cfg)

    total_hours = duration_days * 24.0
    max_rate = max(HOURLY_ARRIVAL_RATES) * max(DAY_MULTIPLIERS) * cfg.arrival_multiplier * 2.5

    if record_queues:
        env.process(ed.sample_queues(interval_min=60.0, until_min=total_hours * 60.0))

    def arrival_generator():
        t_hr = 0.0
        idx = 0
        while True:
            if max_patients is not None and idx >= max_patients:
                break
            if max_patients is None and t_hr >= total_hours:
                break
            u = rng.random()
            dt_hr = -np.log(u) / max_rate
            t_hr += dt_hr
            if max_patients is None and t_hr >= total_hours:
                break

            lam_t, is_surge = _instant_rate(t_hr, cfg.arrival_multiplier)
            if rng.random() <= lam_t / max_rate:
                yield env.timeout(dt_hr * 60.0)
                idx += 1
                probs = TRIAGE_PROBS_SURGE if is_surge else TRIAGE_PROBS_NORMAL
                triage = int(rng.choice(list(probs.keys()), p=list(probs.values())))
                reg_svc = float(rng.gamma(3.0, 1.0))
                triage_svc = float(rng.lognormal(1.40, 0.45))
                if triage == 1:
                    consult_svc = float(rng.lognormal(3.00, 0.40))
                elif triage == 2:
                    consult_svc = float(rng.lognormal(2.60, 0.40))
                else:
                    consult_svc = float(rng.lognormal(2.10, 0.35))
                needs_diag = int(rng.random() < DIAGNOSTIC_PROB[triage])
                diag_svc = float(rng.gamma(4.0, 4.5)) if needs_diag else 0.0

                env.process(
                    ed.patient_process(
                        f"P{idx:05d}",
                        triage,
                        reg_svc,
                        triage_svc,
                        consult_svc,
                        needs_diag,
                        diag_svc,
                    )
                )
            else:
                yield env.timeout(dt_hr * 60.0)

    t_wall_0 = time.perf_counter()
    env.process(arrival_generator())
    env.run()
    wall_sec = time.perf_counter() - t_wall_0

    rec_df = pd.DataFrame(ed.records)
    horizon_min = max(env.now, 1.0)
    horizon_hr = horizon_min / 60.0

    # Utilization metrics
    util_reg = ed.busy_time["reg"] / (cfg.n_reg_clerks * horizon_min)
    util_triage = ed.busy_time["triage"] / (cfg.n_triage_nurses * horizon_min)
    util_doc = ed.busy_time["doctor"] / (cfg.n_doctors * horizon_min)
    util_bed = ed.busy_time["bed"] / (cfg.n_beds * horizon_min)
    util_diag = ed.busy_time["diag"] / (cfg.n_diagnostics * horizon_min)

    mean_wait = float(rec_df["total_wait_min"].mean())
    p95_wait = float(np.percentile(rec_df["total_wait_min"], 95))
    max_wait = float(rec_df["total_wait_min"].max())
    mean_los = float(rec_df["total_los_min"].mean())

    wait_by_triage = rec_df.groupby("triage_level")["total_wait_min"].mean().to_dict()

    # Economic cost per hour: staffing/bed + patient waiting penalty
    op_cost_hr = cfg.hourly_operating_cost_bdt()
    arrivals_per_hr = len(rec_df) / horizon_hr
    wait_penalty_hr = (
        arrivals_per_hr
        * (mean_wait / 60.0)
        * COST_ASSUMPTIONS_BDT["patient_wait_penalty_per_hr"]
    )

    summary = {
        "scenario": cfg.name,
        "seed": seed,
        "n_patients": len(rec_df),
        "wall_sec": wall_sec,
        "mean_wait_min": mean_wait,
        "p95_wait_min": p95_wait,
        "max_wait_min": max_wait,
        "mean_los_min": mean_los,
        "wait_triage_1_min": float(wait_by_triage.get(1, 0.0)),
        "wait_triage_2_min": float(wait_by_triage.get(2, 0.0)),
        "wait_triage_3_min": float(wait_by_triage.get(3, 0.0)),
        "util_reg": util_reg,
        "util_triage": util_triage,
        "util_doctor": util_doc,
        "util_bed": util_bed,
        "util_diag": util_diag,
        "op_cost_bdt_hr": op_cost_hr,
        "wait_penalty_bdt_hr": wait_penalty_hr,
        "total_cost_bdt_hr": op_cost_hr + wait_penalty_hr,
    }
    if record_queues:
        summary["queue_df"] = pd.DataFrame(ed.queue_samples)
        summary["records_df"] = rec_df
    return summary
