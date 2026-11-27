# 02. Problem Statement and Objectives

## Why Traditional Model Selection Fails Under Budgets
1. **Slow Full-Data Evaluation:** Training every candidate on `28,934` rows wastes time on poor configurations.
2. **Single-Objective Blindness:** Picking the highest ROC-AUC ignores latency, memory, and energy cost.
3. **Target Leakage Risk:** Including post-call `duration` artificially inflates AUC above `0.93`, which fails in real pre-call deployment.
4. **Imbalanced Class Collapse:** Only `11.7%` of customers subscribe (`y = yes`), so a default `0.50` probability threshold yields low recall (`~22%`).

## Official Capstone Objectives (KLCAP-2026-00160)
- **O1 – Problem Validation & Governance:** Leakage-free dataset handling (`duration` excluded), deterministic `64/16/20` split, and documented architecture.
- **O2 – Reproducible Reference Baseline:** Working Microsoft FLAML baseline (`src/experiments/baseline.py`) evaluated at `60s`, `120s`, and `300s`.
- **O3 – Differentiating Technical Contribution:** Custom FLAML-independent `SuccessiveHalvingController` (`src/optimization/successive_halving.py`) + `constrained_pareto_selection` (`src/optimization/pareto.py`).
- **O4 – Complete Integrated System:** Stdlib REST API (`src/api/server.py`), SQLite persistence (`src/db/database.py`), and 14-page interactive dashboard (`src/web/index.html`).
- **O5 – Independent Acceptance & KPIs:** Formal `AC-1..4` and `NT-1..6` harness (`src/experiments/acceptance.py`) and honest `KPI-1..6` reporting.
