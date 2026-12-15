# MetroCare General Hospital (Dhaka) — ED Simulation & Resource Planning

**Course:** CSE 413: Simulation & Modeling Lab (Autumn 2026)  
**Student:** Md Fahad Rahman (`0432320005101071`)  
**Random Seed:** `1071`

## Directory Structure
- `src/config.py`: Resource configurations, Dhaka ED arrival profile, surge windows, and BDT cost assumptions.
- `src/data_generator.py`: 14-day synthetic NHPP dataset generator (no PII, peak hours, surges).
- `src/analysis.py`: FR-01 EDA and FR-02 distribution fitting with K-S & Chi-square tests.
- `src/math_model.py`: FR-03 M/M/c (Erlang-C) and non-preemptive priority M/G/c queueing models.
- `src/sim_engine.py`: FR-04 SimPy discrete-event simulation with priority queues and anti-starvation aging.
- `src/experiments.py`: FR-05 Monte Carlo (30 replications, 95% CIs), FR-06 held-out validation, FR-07 scenario analysis, and NFR-03 10,000-patient benchmark.
- `src/visualization.py`: FR-08 Matplotlib figure generation.
- `src/generate_pdf.py`: Generates the formatted PDF report with UITS cover page and 1-inch top/left margins.
- `run_all.py`: End-to-end execution script.
- `tests/test_ed_simulation.py`: Automated verification tests (`pytest`).

## How to Reproduce
```bash
pip install simpy scipy pandas numpy matplotlib reportlab pytest
python run_all.py
python -m pytest tests/ -v
python src/generate_pdf.py
```
