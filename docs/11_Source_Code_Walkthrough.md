# 11. Source Code Walkthrough

| File / Folder | Purpose | Key Functions / Classes |
|---|---|---|
| `src/data/loader.py` | Reads semicolon CSVs safely | `load_dataset()` |
| `src/data/validator.py` | Schema, domain & range checks | `validate_bank_marketing_dataset()` |
| `src/data/splitter.py` | 64/16/20 stratified split & overlap assertions | `split_dataset()`, `DatasetSplit` |
| `src/data/preprocessing.py` | Train-only imputer + OneHotEncoder (`50` cols) | `build_preprocessor()`, `fit_transform_splits()` |
| `src/optimization/space.py` | Hyperparameter sampling & estimator factory | `sample_candidate_configs()`, `create_estimator_from_config()` |
| `src/optimization/successive_halving.py` | Multi-fidelity rungs, pruning, budget & progress | `SuccessiveHalvingController` |
| `src/optimization/pareto.py` | Feasibility, Pareto dominance, knee-point, TDP proxy | `constrained_pareto_selection()`, `compute_energy_carbon_proxy()` |
| `src/metrics/classification.py` | Accuracy, precision, recall, F1, ROC-AUC, PR-AUC | `evaluate_classification()` |
| `src/metrics/calibration.py` | 10-bin Expected Calibration Error (ECE) | `compute_expected_calibration_error()` |
| `src/metrics/regret.py` | Cumulative search regret & quality under budget | `calculate_search_regret()` |
| `src/metrics/slices.py` | Subgroup metrics (`age_bracket`, `marital_status`, etc.) | `evaluate_condition_slices()` |
| `src/experiments/baseline.py` | O2 FLAML reference baseline runner | `run_baseline_experiment()` |
| `src/experiments/multifidelity_experiment.py` | O3 end-to-end orchestrator | `run_multifidelity_experiment()` |
| `src/experiments/explainability.py` | Permutation importance, F1 threshold, ablation | `optimize_decision_threshold()` |
| `src/experiments/acceptance.py` | AC-1..4 & NT-1..6 harness + `NT-5` fairness guard | `run_full_acceptance_suite()`, `validate_comparison_fairness()` |
| `src/db/database.py` | SQLite persistence (4 tables) | `init_db()`, `record_experiment()`, `record_candidates()`, `record_prediction()` |
| `src/api/server.py` | Stdlib HTTP server & `dispatch_api_request()` | `dispatch_api_request()`, `run_server()` |
| `src/web/index.html` | 14-page dark SaaS dashboard + Canvas charts | `refreshDashboard()`, `drawPareto()`, `drawExplainDiagnostics()` |
