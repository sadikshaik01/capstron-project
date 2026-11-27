# 15. Testing and Troubleshooting Guide

## Step-by-Step Verification Checklist

| Step | Command / Action | Expected Output | Status |
|---|---|---|---|
| 1 | `cd c:\bank+marketing` & `.\.venv\Scripts\python.exe --version` | `Python 3.12.14` | Not tested |
| 2 | `.\.venv\Scripts\python.exe -m pytest -q` | `133 passed` in ~35–42s | Not tested |
| 3 | `.\.venv\Scripts\python.exe scripts/run_acceptance.py` | Exit `0`, `AC-1..4` & `NT-1..6` `[PASS]` | Not tested |
| 4 | `.\.venv\Scripts\python.exe scripts/run_dashboard.py` | Server listening on `http://127.0.0.1:8000/` | Not tested |
| 5 | Open `http://127.0.0.1:8000/` in browser | Overview loads live model, ROC-AUC, runtime, energy proxy | Not tested |
| 6 | Check Tab 2 (`Dataset`) | `45,211` rows, `duration` excluded, 8 preview rows | Not tested |
| 7 | Tabs 3–5 (`Config -> Run -> Live Monitoring`) | Experiment launches; elapsed/rung/logs update live | Not tested |
| 8 | Tab 6 (`Multi-Fidelity`) | Rung ladder + stacked bar chart match `search_history.json` | Not tested |
| 9 | Tab 7 (`Model Comparison`) | Bar chart, scatter plot, and SQLite runs table load | Not tested |
| 10 | Tab 8 (`Pareto Analysis`) | Frontier plot & rationale load from `/api/pareto` | Not tested |
| 11 | Tab 9 (`Explainability`) | Importance, ROC, Threshold Sweep, Calibration, CM, Slices load | Not tested |
| 12 | Tab 10 (`Energy & Carbon`) | TDP proxy cards & disclaimer (`is_measured=false`) | Not tested |
| 13 | Tab 11 (`Prediction Demo`) | Valid input returns probability; invalid age `10` shows error | Not tested |
| 14 | Tab 12 (`Final Results`) | Shows summary, `AC`/`NT`/`KPI` table, CSV/JSON downloads | Not tested |
| 15 | Restart `run_dashboard.py` and refresh | All runs persist via `results/experiments.db` | Not tested |

## Common Troubleshooting
- **Port 8000 already in use:** Stop the old Python process or pass `--port 8080` if supported / close old terminal.
- **No model bundle found on `/api/predict`:** Run `.\.venv\Scripts\python.exe scripts/run_multifidelity.py --budget 60.0 --candidates 12 --seed 42`.
- **`ModuleNotFoundError: No module named 'src'`:** Always run commands from `c:\bank+marketing` using `.\.venv\Scripts\python.exe`.
