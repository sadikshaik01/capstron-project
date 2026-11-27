# 18. Limitations and Future Scope

## Verified Current Limitations
1. **KPI-1 (+5% ROC-AUC Target) Not Achieved:** O3 (`0.79746`) is `-0.165%` below matched 120s O2 (`0.79878`) because early pruning and the 4-estimator scikit-learn space trade slight peak AUC for speed.
2. **No Physical Energy Measurement on Windows:** `EnergyTracker` reports `hardware_unsupported`; all Joule and `gCO₂` numbers are linear TDP proxy estimates (`is_measured=False`).
3. **KPI-2 Multi-Trial Latency Bounds:** Current evidence has `< 30` repeated trials per condition, so `p50/p95/p99` statistical bounds remain `INCONCLUSIVE`.
4. **Static Grid Carbon Factor:** Uses a declared constant (`475.0 gCO₂/kWh`) rather than a live regional grid API.
5. **Linear Convergence Warning on Unscaled `lrl1`:** With `scale_numeric: false`, `lrl1` (`saga`) reaches `max_iter=400` without converging, scoring `~0.40` AUC.

## Future Scope
1. Run `N >= 30` repeated trials on Linux with Intel RAPL `sysfs` enabled to verify `KPI-2` (`p95`) and `KPI-5` with physical energy counters.
2. Add gradient-boosted trees (`LightGBM` / `HistGradientBoostingClassifier`) and optional per-estimator scaling for linear models.
3. Connect live regional carbon-intensity APIs for real-time carbon-aware scheduling.
