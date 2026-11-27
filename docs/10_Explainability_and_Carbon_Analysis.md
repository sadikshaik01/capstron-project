# 10. Explainability and Carbon Analysis

## Explainability (`src/experiments/explainability.py`)
1. **Permutation Feature Importance (`compute_permutation_feature_importance`):** Shuffles one feature at a time on `X_val` (`n_repeats=5`) and measures the drop in `roc_auc`. Top features in `ad02e245` include `contact_unknown`, `month_apr`, `month_jun`, and `pdays`.
2. **Validation-Only Threshold Optimization (`optimize_decision_threshold`):** Scans `100` thresholds in `[0.05, 0.95]` on `y_val` to maximize F1. For `ad02e245`, the optimal threshold `0.2045` raised held-out test recall from `22.12%` (at `0.50`) to `51.70%` without touching `X_test` during tuning.
3. **Local Feature Ablation (`compute_local_feature_ablation`):** Zeroes one encoded feature at a time for a single customer row to show sensitivity (explicitly labeled as perturbation sensitivity, not causal SHAP).

## Energy & Carbon Proxy (`src/experiments/telemetry.py`, `src/optimization/pareto.py`)
- **Hardware Status on Windows AMD64:** `EnergyTracker` detects no Intel RAPL or IPMI sensor and sets `is_measured = False`, `status = "hardware_unsupported"`.
- **TDP Proxy Model (`compute_energy_carbon_proxy`):** Estimates power from CPU utilization normalized by logical core count (`idle_power_watts = 15.0 W`, `max_tdp_watts = 65.0 W`) multiplied by runtime, and converts Joules to `gCO₂` using `grid_carbon_intensity_g_per_kwh = 475.0` (declared IEA global reference factor in `configs/multifidelity.yaml`).
- **Strict Rule:** Energy and carbon are **always** labeled as software proxy estimates, never physical measurements.
