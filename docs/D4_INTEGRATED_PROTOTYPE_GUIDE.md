# Deliverable D4: Integrated Prototype, Web Dashboard & REST API Guide

> **Correction notice (2026-11-28):** Consult `API_DOCUMENTATION.md` for the
> current implemented API contract. In particular, `/api/dataset/validate` is
> now implemented, while claims for endpoints not listed there should be
> treated as historical documentation, not live functionality.

**Project Title:** A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection  
**Project ID:** KLCAP-2026-00160  
**Target Milestone:** Objective 4 (O4) Complete Integrated Prototype  

---

## 1. Prototype Overview

The integrated prototype delivers a complete, demonstrable research software system featuring:
1. **Interactive Web Dashboard:** A responsive single-page application implementing all 12 required sections.
2. **REST API Server:** Multi-threaded HTTP server providing programmatically accessible endpoints.
3. **Database Persistence:** SQLite database (`results/experiments.db`) tracking runs, candidate evaluations, prediction audit logs, and acceptance tests.
4. **Interactive Prediction Engine:** Real-time customer subscription scoring with threshold decisions and local perturbation sensitivity explanations.

---

## 2. Web Dashboard Architecture (12 Required Sections)

The web dashboard is served directly by the backend at `http://127.0.0.1:8000/`. It comprises twelve distinct, fully interactive modules:

1. **Overview Dashboard:** Live KPI cards (Best ROC-AUC, Tuned F1, Speedup, Energy Reduction), system health badge, and specification compliance overview.
2. **Dataset Management:** UCI Bank Marketing dataset characteristics, 45,211 rows, target class balance (11.7%), 15 pre-contact features, leakage warnings on `duration`, and an interactive 10-row data preview table.
3. **Experiment Configuration:** Interactive parameter control to configure search budgets (10s to 600s), candidate pool size (4 to 32), random seed, and Pareto selection strategy (`knee_point`, `best_quality`, `lowest_cost`).
4. **Live Experiment Monitoring:** Real-time progress bar, elapsed time, budget remaining, candidate counter, live event console logs, and background worker state.
5. **Model Comparison:** Comprehensive sortable table comparing all baseline (O2) and multi-fidelity (O3) experiments across accuracy, F1, ROC-AUC, ECE calibration, memory, and energy.
6. **Multi-Fidelity Search Visualizer:** Interactive 4-rung ladder displaying candidate promotion, pruning, and early termination across 12.5%, 25%, 50%, and 100% data rungs.
7. **Pareto Analysis & Trade-Offs:** Interactive 2D scatter plot rendering the non-dominated quality-cost frontier, highlighting the selected balanced knee-point model and auditable rejection reasons.
8. **Explainability & Assurance:** Horizontal bar chart of model-agnostic permutation feature importances, calibration curve with Expected Calibration Error (ECE), threshold comparison, and demographic condition slices.
9. **Energy & Carbon Monitoring:** Comparative telemetry cards displaying energy in Joules, carbon footprint in grams, and transparent Thermal Design Power (TDP) methodology.
10. **Experiment History:** Tabular repository of all past runs with timestamps, parameter configurations, and artifact inspection links.
11. **Live Customer Prediction:** Interactive form with all 15 pre-contact customer features, probability gauge, decision badges at $th=0.50$ and $th^*=0.2591$, inference latency, and local feature sensitivity explanations.
12. **Reports & Exports:** One-click downloads for tabular CSV summaries, full JSON experiment manifests, and acceptance audit records.

---

## 3. REST API Specification

### Health & System Status
- `GET /api/health`: Service health, version, project ID, and UTC timestamp.
- `GET /api/overview`: Aggregate KPIs, best model summary, and overall system status.

### Dataset Endpoints
- `GET /api/dataset/info`: Dataset dimensions, target column, feature list, and SHA-256 provenance.
- `GET /api/dataset/preview?limit=15`: First $N$ records in JSON tabular format.
- `POST /api/dataset/validate`: Validates an uploaded dataset against the required schema.

### Experiment Management
- `GET /api/experiments`: List all recorded experiments from the SQLite database.
- `GET /api/experiments/{id}`: Detailed metrics, hyperparameters, and search history for an experiment.
- `POST /api/experiments/run`: Launches a background baseline or multi-fidelity experiment.
- `GET /api/experiments/active`: Real-time status, elapsed time, and event logs for the active experiment.

### Model Analysis & Explainability
- `GET /api/models/comparison`: Full cross-method comparison table.
- `GET /api/pareto`: Non-dominated Pareto frontier coordinates and selection rationale.
- `GET /api/explainability`: Permutation importances, threshold tuning, and condition slices.
- `GET /api/telemetry`: CPU, memory, power proxy, and carbon intensity factors.

### Inference & Batch Scoring
- `POST /api/predict`: Real-time single customer JSON inference with local ablation explanations.
- `POST /api/predict/batch`: Multipart or raw CSV batch scoring, returning downloadable scored CSV.

### Acceptance & Exports
- `GET /api/acceptance`: Results of AC-1..4 and NT-1..6 automated verification.
- `GET /api/reports/export?format=csv|json`: Tabular export of all experiment results.

---

## 4. Startup & Execution Instructions

### Launch the Complete Dashboard & API:
```powershell
.\.venv\Scripts\python.exe scripts/run_dashboard.py
```
Open your browser at `http://127.0.0.1:8000/`.

### Launch the Acceptance Harness CLI:
```powershell
.\.venv\Scripts\python.exe scripts/run_acceptance.py
```
