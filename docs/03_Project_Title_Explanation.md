# 03. Project Title Explanation

**Official Specification Title:**  
*Budget-Aware AutoML Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection* (ID: `KLCAP-2026-00160`)

**Working Repository / Report Title:**  
*A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection*

> **Title Alignment Note:** Both titles describe the exact same system. The KL specification highlights *Carbon-Normalised Model Selection*, while the report title highlights *Explainable Model Selection*. Both are implemented in the repository (`src/optimization/pareto.py` + `src/experiments/explainability.py`).

## Word-by-Word Breakdown
1. **Budget-Aware:** Every search receives a `SearchBudget(wall_clock_seconds=...)` (`src/optimization/interfaces.py`) and checks `time.perf_counter() - start_wall >= time_limit` before every rung and candidate so it never runs unchecked.
2. **AutoML Orchestrator:** Coordinates data loading, preprocessing, candidate sampling (`rf`, `extra_tree`, `lrl1`, `lrl2`), evaluation, selection, and artifact saving in `src/experiments/multifidelity_experiment.py`.
3. **Multi-Fidelity Search:** Evaluates models on progressively larger stratified training subsets (`12.5% → 25% → 50% → 100%`) via `SuccessiveHalvingController`.
4. **Carbon-Normalised Model Selection:** Estimates energy (Joules) and carbon (`gCO₂`) using a transparent TDP linear proxy (`compute_energy_carbon_proxy` in `src/optimization/pareto.py`) and supports `cost_metric: carbon_proxy_grams` in `constrained_pareto_selection()`.
5. **Explainable Model Selection:** Provides selection rationales, rejection audits, validation permutation importance, F1 threshold optimization, and local zero-ablation sensitivity (`src/experiments/explainability.py`).
