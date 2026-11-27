# 19. Complete Project Workflow (20-Stage End-to-End Trace)

1. **Raw Dataset Input:** `bank/bank-full.csv` (`45,211 × 17`).
2. **Data Loading:** `src/data/loader.py` (`load_dataset`) reads `;`-delimited CSV preserving `"unknown"`.
3. **Data Validation:** `src/data/validator.py` checks schema, target values, and numeric bounds.
4. **Leakage Policy:** `duration` is excluded via `excluded_features: ["duration"]`.
5. **Stratified Splitting:** `src/data/splitter.py` creates disjoint `28,934 / 7,234 / 9,043` partitions (`seed=42`).
6. **Train-Only Preprocessing:** `src/data/preprocessing.py` fits median imputer + `OneHotEncoder` on `X_train` (`50` features).
7. **Candidate Sampling:** `src/optimization/space.py` samples `12` reproducible configs (`rf`, `extra_tree`, `lrl1`, `lrl2`).
8. **Multi-Fidelity Rung 1–3:** `SuccessiveHalvingController` evaluates on `12.5% → 25% → 50%` stratified subsets.
9. **Early Stopping & Promotion:** Weak candidates are marked `STOPPED_EARLY`; top `min_finalists` (`3`) advance.
10. **Budget Guard:** `SearchBudget(wall_clock_seconds)` halts before exceeding time limit.
11. **Full-Fidelity Evaluation:** Survivors train on `100%` (`28,934` rows) and score on `X_val` (`7,234` rows).
12. **Energy & Carbon Proxy:** `compute_energy_carbon_proxy()` computes TDP Joules and `gCO₂` estimates (`is_measured=False`).
13. **Constrained Pareto Selection:** `constrained_pareto_selection()` filters feasibility and picks the `knee_point` (`cand_001_rf`).
14. **Final Model Refit:** Winning config is refitted on full `X_train`.
15. **Validation Explainability & Threshold:** Permutation importance + F1 threshold (`0.2045`) computed strictly on `X_val`.
16. **Single Held-Out Test Eval:** `X_test` (`9,043` rows) evaluated once (`ROC-AUC=0.79746`, `ECE=0.01474`, slices).
17. **Artifact Persistence:** Saved to `results/models/`, `results/metrics/`, `results/logs/`, `results/predictions/`, `results/plots/`.
18. **SQLite Sync:** `src/db/database.py` persists `experiments` and `candidates` tables.
19. **REST API & Prediction:** `src/api/server.py` serves live metrics and validated `/api/predict` inference.
20. **14-Page Dashboard:** `src/web/index.html` renders all live KPIs, 12 real-data charts, and acceptance tables.
