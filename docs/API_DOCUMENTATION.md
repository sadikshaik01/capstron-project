# API Documentation

The server is implemented with Python's `ThreadingHTTPServer`, not FastAPI.
Start it with `scripts/run_dashboard.py`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Dependency-aware health state (`READY` or `DEGRADED`). |
| GET | `/api/overview` | Stored experiment overview; no fabricated fallback KPIs. |
| GET | `/api/dataset/info` | Validated current dataset facts and digest. |
| GET | `/api/dataset/preview?limit=1..100` | Safe source preview. |
| POST | `/api/dataset/validate` | Validate the bundled source dataset. |
| GET | `/api/experiments`, `/api/experiments/{id}` | Stored experiment history/detail. |
| POST | `/api/experiments/run` | Queue `baseline` or `multifidelity` experiment; returns `202`. |
| GET | `/api/experiments/active` | Background task state. |
| GET | `/api/models/comparison` | Historical run table (not automatically acceptance evidence). |
| GET | `/api/pareto`, `/api/multifidelity` | O3 candidate/promotion details. |
| GET | `/api/explainability`, `/api/charts/diagnostics` | Recorded explainability/diagnostic output. |
| GET | `/api/telemetry` | Explicit direct/proxy telemetry metadata. |
| GET | `/api/results/latest` | Latest artifacts and current acceptance report if generated. |
| GET | `/api/acceptance` | Read-only current report; never generates evidence on GET. |
| POST | `/api/predict` | Validate and score one customer payload. |
| GET | `/api/reports/export?format=json|csv` | Export stored experiment summaries. |

`POST /api/experiments/run` fields: `task_type` (`baseline` or
`multifidelity`), positive finite `budget`, integer `seed`, positive integer
`candidates`, O3 `strategy` (`knee_point`, `best_quality`, `lowest_cost`), and
`cost_metric` (`wall_clock_seconds`, `energy_proxy_joules`, or
`carbon_proxy_grams`). Invalid JSON/values return HTTP 400.

The server records prediction logs and reads an isolated database path in tests;
normal server startup uses the project database. Never expose a production
system with this unauthenticated demonstration API.
