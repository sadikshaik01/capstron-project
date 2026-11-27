# 16. Project Demonstration Guide (Faculty Review Script)

**Total Demo Time:** ~8–10 minutes

1. **Start Server:** Run `.\.venv\Scripts\python.exe scripts/run_dashboard.py` and open `http://127.0.0.1:8000/`.
2. **Tab 1 (Overview):** Explain the 7-stage pipeline and point out the latest O3 winner (`rf`, ROC-AUC `0.7975`, runtime, and TDP proxy label).
3. **Tab 2 (Dataset):** Show `45,211` rows and explain why `duration` is excluded (prevents post-call target leakage).
4. **Tabs 3–5 (Config $\rightarrow$ Run $\rightarrow$ Live Monitoring):** Set `budget=60s`, `seed=42`, `candidates=12`, `strategy=knee_point`, `cost=carbon_proxy_grams` and click Launch. Show live rung updates (`1.5s` polling).
5. **Tab 6 (Multi-Fidelity):** Explain `12 → 6 → 3 → 3` progression: weak models are pruned early at `12.5%` and `25%` data while 3 finalists reach `100%`.
6. **Tab 8 (Pareto Analysis):** Show how `cand_001_rf` achieves the best quality and lowest carbon proxy among finalists.
7. **Tab 9 (Explainability):** Show Permutation Feature Importance, ROC Curve, Calibration Curve (`ECE = 0.01474`), and Threshold Sweep (`0.2045` improves recall from `22.1%` to `51.7%`).
8. **Tab 10 (Energy & Carbon):** Emphasize academic honesty—Windows lacks RAPL hardware counters, so energy (`182.73 J`) and carbon (`0.02411 gCO₂`) are explicitly labeled **TDP proxy estimates**.
9. **Tab 11 (Prediction Demo):** Score a customer and show both `0.50` and tuned `0.2045` decisions plus local feature sensitivities.
10. **Tab 12 (Final Results):** Show `AC-1..4` PASS, `NT-1..6` PASS, and honestly explain why `KPI-1` (`+5%` AUC target) is FAIL.
