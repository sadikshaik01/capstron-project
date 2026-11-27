# 12. Backend, Frontend, API, and Database

## Backend (`src/api/server.py`)
Built on Python's standard library `ThreadingHTTPServer` + `BaseHTTPRequestHandler`, routing all HTTP calls through an in-memory `dispatch_api_request(method, path, body)` function so tests run without socket binding.

## Complete API Reference

| Method | Endpoint | Purpose | Output Summary |
|---|---|---|---|
| `GET` | `/api/health` | Service health check | `status="HEALTHY"`, `project_id="KLCAP-2026-00160"` |
| `GET` | `/api/overview` | Aggregate dashboard KPIs | `total_experiments`, `best_roc_auc`, `speedup_factor`, O3 proxy energy |
| `GET` | `/api/dataset/info` | Dataset metadata & leakage policy | `45,211` rows, `excluded_features=["duration"]`, `encoded_dimensions=50` |
| `GET` | `/api/dataset/preview?limit=8` | Sample raw rows | `columns` + `rows` |
| `GET` | `/api/experiments` | All runs from SQLite | `count` + `experiments` list |
| `GET` | `/api/experiments/active` | Live background run progress | `status`, `current_rung`, `completed_candidates`, `elapsed_seconds` |
| `POST` | `/api/experiments/run` | Launch O2 or O3 in background | `task_type`, `budget`, `seed`, `candidates`, `strategy`, `cost_metric` |
| `GET` | `/api/multifidelity` | Rung progression & DB candidates | `rungs`, `total_evaluations`, `candidates` |
| `GET` | `/api/models/comparison` | Full comparison table | All O2 & O3 summary rows |
| `GET` | `/api/pareto` | Pareto frontier & rationale | `all_candidates`, `pareto_frontier`, `cost_metric`, `selected_candidate_id` |
| `GET` | `/api/explainability` | Importance, threshold & slices | `global_permutation_importance`, `decision_threshold_analysis`, `condition_slices` |
| `GET` | `/api/telemetry` | Energy/carbon proxy & limitations | `is_measured=false`, `o3_energy_proxy_joules`, `o3_carbon_proxy_grams` |
| `GET` | `/api/charts/diagnostics` | Real ROC, sweep, calibration, CM | `roc_curve`, `threshold_sweep`, `calibration`, `confusion_matrix_*` |
| `GET` | `/api/results/latest` | Unified final results bundle | `o3_metrics`, `o3_manifest`, `o2_metrics`, `acceptance` |
| `GET` | `/api/acceptance` | AC-1..4, NT-1..6 & KPI report | `acceptance_report.json` contents |
| `GET` | `/api/reports/export?format=csv` | Download experiment summary | CSV attachment or JSON |
| `POST` | `/api/predict` | Validated single-customer inference | Probability, `0.50` vs tuned decision, latency, local sensitivities |

## SQLite Database (`results/experiments.db`, `src/db/database.py`)
1. `experiments`: Run-level metadata, budget, runtime, model, test metrics, energy/carbon proxy.
2. `candidates`: Candidate-level rung, fidelity, validation score, runtime, status (`PROMOTED`/`STOPPED_EARLY`/`COMPLETED`), rejection reason.
3. `prediction_logs`: Audit trail of every `/api/predict` call.
4. `acceptance_records`: Audit log of `AC-1..4` and `NT-1..6` executions.
