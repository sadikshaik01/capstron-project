# Capstone Report Figures (`report_figures/`)

This directory contains the 7 verified engineering figures generated for the final capstone report:

> **"A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection"**  
> Project ID: **KLCAP-2026-00160**

All figures are provided in both high-resolution **PNG** (300 DPI) and editable **SVG** (`svg.fonttype = none`) formats, generated deterministically from `generate_report_figures.py`.

---

## Regeneration Command

```powershell
cd c:\bank+marketing
.\.venv\Scripts\python.exe report_figures\generate_report_figures.py
```

---

## Figure Index & Verified Project Evidence

| Figure | Files | Description | Verified Project Evidence Sources |
| :--- | :--- | :--- | :--- |
| **Figure 0.1** | `figure_0_1.png`, `figure_0_1.svg` | **Project Mechanism and Evidence Boundary** — Separates directly measured outputs, TDP software proxy estimates, and unsupported hardware/KPI claims. | `src/experiments/telemetry.py`, `src/optimization/pareto.py`, `results/metrics/o3_multifidelity_20261110T140247Z_0a6a38e4_manifest.json`, `results/acceptance/acceptance_report.json` |
| **Figure 4.1** | `figure_4_1.png`, `figure_4_1.svg` | **Proposed System Architecture** — Four-layer modular architecture across `src/web/`, `src/api/`, `src/db/`, `src/experiments/`, `src/optimization/`, `src/metrics/`, and `src/data/`. | `src/` module layout, `scripts/run_dashboard.py`, `scripts/run_acceptance.py` |
| **Figure 4.2** | `figure_4_2.png`, `figure_4_2.svg` | **Successive Halving Schedule** — Candidate progression `12 → 6 → 3 → 1` across `12.5%`, `25%`, `50%`, and `100%` training fidelity (`6`, `3`, `2` pruned; `22` total evaluations). | `src/optimization/successive_halving.py`, `configs/multifidelity.yaml`, `results/logs/o3_multifidelity_20261110T140247Z_0a6a38e4/search_history.json` |
| **Figure 4.3** | `figure_4_3.png`, `figure_4_3.svg` | **End-to-End System Workflow** — Execution flow from dataset validation through train-only preprocessing, multi-fidelity search, Pareto selection, validation explainability, single test evaluation, and persistence. | `src/experiments/multifidelity_experiment.py`, `src/experiments/explainability.py`, `results/metrics/o3_multifidelity_20261110T140247Z_0a6a38e4.json` |
| **Figure 4.4** | `figure_4_4.png`, `figure_4_4.svg` | **Dataset Partition and Preprocessing Flow** — `45,211 × 17` raw data, `duration` exclusion, stratified `64/16/20` split (`28,934 / 7,234 / 9,043`), and train-only `ColumnTransformer` producing `50` features. | `bank/bank-full.csv`, `src/data/splitter.py`, `src/data/preprocessing.py`, `results/acceptance/acceptance_report.json` |
| **Figure 6.1** | `figure_6_1.png`, `figure_6_1.svg` | **Verification and Acceptance Evidence Flow** — Distinguishes `129/129` passing tests and `AC-1..4` / `NT-1..6` (`PASS`) from `KPI-1` (`FAIL`) and proxy/single-run caveats. | `tests/` (`pytest -q`: 129 passed), `src/experiments/acceptance.py`, `results/acceptance/acceptance_report.json` |
| **Figure 7.1** | `figure_7_1.png`, `figure_7_1.svg` | **O2 and O3 Search Runtime Comparison** — Matched 120s budget (`seed=42`) runtime comparison: O2 (`120.050 s`, `31c450ee`) vs O3 (`28.7765 s`, `0a6a38e4`), `4.17×` speedup with explicit energy-proxy caveat. | `results/metrics/o2_flaml_20261110T135526Z_31c450ee.json`, `results/metrics/o3_multifidelity_20261110T140247Z_0a6a38e4.json` |
