# 04. System Architecture

## Layered Architecture

```text
[14-Page Dark SaaS Dashboard: src/web/index.html]
                       |  HTTP / JSON (fetch)
                       v
[Stdlib REST API Server: src/api/server.py (ThreadingHTTPServer)]
          |                                   |
          v                                   v
[SQLite DB: src/db/database.py]    [Experiment Runners: src/experiments/]
 (experiments, candidates,          (baseline.py, multifidelity_experiment.py,
  prediction_logs, acceptance)       explainability.py, acceptance.py)
                                              |
                       +----------------------+----------------------+
                       v                                             v
[Optimization: src/optimization/]                  [Metrics & Telemetry: src/metrics/]
 (space.py, successive_halving.py, pareto.py)       (classification, calibration, regret, slices)
                       \                                             /
                        +--------------------+----------------------+
                                             v
                        [Data & Preprocessing: src/data/]
                         (loader.py, validator.py, splitter.py, preprocessing.py)
```

## Key Architectural Principles
1. **Zero External Web Framework Bloat:** Uses Python's built-in `http.server` + `sqlite3` + vanilla HTML5/Canvas JS so it runs reliably offline.
2. **Socketless API Dispatch:** `dispatch_api_request()` in `src/api/server.py` allows pytest to test all HTTP routes in-memory without port conflicts.
3. **Strict Train/Val/Test Isolation:** `X_test` (`9,043` rows) is never touched during preprocessing, search, Pareto selection, or threshold tuning.
