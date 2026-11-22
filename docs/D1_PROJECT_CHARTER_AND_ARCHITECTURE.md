# Deliverable D1: Project Charter, Architecture & Requirement Traceability

**Project Title:** A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection  
**Official KL University Specification:** KLCAP-2026-00160 — Budget-Aware AutoML Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection  
**Institution:** KL University • Department of Computer Science & Engineering  
**Specialization:** AI for Computational Intelligence  
**Author / Candidate:** Capstone Research Team (KLCAP-2026-00160)  
**Milestone:** Capstone Final Defense / Review Deliverable Package  

---

## 1. Executive Summary & Problem Statement

Automated Machine Learning (AutoML) has revolutionized algorithm selection and hyperparameter tuning by democratizing model development. However, current production AutoML systems (e.g., standard FLAML, Auto-sklearn, TPOT) suffer from four foundational deficiencies:

1. **Exhaustive Compute Waste:** Evaluating every architectural candidate at 100% data fidelity expends massive CPU/GPU hours and kilowatt-hours on unpromising models that could have been pruned early.
2. **Target Leakage in Tabular Baselines:** In real-world telemarketing datasets (such as the UCI Bank Marketing benchmark), post-contact duration (`duration`) is frequently included in published models, creating fatal forward leakage that yields artificially inflated ROC-AUC (>0.93) which cannot be used for pre-contact decision support.
3. **Class Imbalance Blindness:** Rigid adherence to the arbitrary default decision threshold ($th=0.50$) severely degrades positive class recall (dropping to ~19.6% on the 88.3% / 11.7% imbalanced bank telemarketing dataset).
4. **Single-Objective Model Selection:** Frameworks optimize purely for validation score without balancing computational cost, inference latency, memory footprint, or carbon impact, obscuring trade-offs behind black-box decisions.

### Proposed Solution
The KLCAP-2026-00160 framework introduces an end-to-end, budget-aware AutoML orchestrator that:
- Strictly prevents target leakage by excluding post-call features and freezing preprocessing on training data only.
- Implements Successive Halving ($\eta=2$) across 4 data-fidelity rungs (12.5%, 25%, 50%, 100%) with early stopping.
- Extracts the non-dominated Pareto frontier balancing predictive quality (ROC-AUC) against computational cost, selecting the balanced knee point.
- Optimizes decision thresholds on held-out validation data ($th^* = 0.2591$) to recover positive deposit recall (+99.2% relative gain) without test leakage.
- Enforces transparent hardware accounting via a linear Thermal Design Power (TDP) proxy model and official carbon grid intensity factors.

---

## 2. Core Objectives (O1 to O4)

- **O1: Leakage-Safe Data Ingestion & Preprocessing:** Load semicolon-delimited CSVs, enforce domain validation, preserve literal `"unknown"` values, exclude `duration`, and compute stratified 64/16/20 train/validation/test partitions.
- **O2: Reproducible Reference Baseline:** Execute and profile standard FLAML AutoML under 60s, 120s, and 300s wall-clock budgets; record telemetry, calibration, and search regret.
- **O3: Multi-Fidelity Optimization & Successive Halving:** Sample configurations across diverse model families (Random Forest, Extra Trees, Logistic Regression), evaluate on fractional subsets, terminate losers early, and enforce strict wall-clock budget limits.
- **O4: Constrained Pareto Selection & Explainability:** Construct the quality-cost Pareto frontier, reject infeasible candidates, select knee points with auditable rationales, provide local ablation and global permutation explainability, and report condition-wise demographic slices.

---

## 3. System Architecture & Component Diagram

```
+-----------------------------------------------------------------------------------+
|                                  USER INTERFACE                                   |
|   +------------------------------------+   +----------------------------------+   |
|   | 12-Section Web Dashboard (HTML5/JS)|   | Command-Line Runners (CLI/Python)|   |
|   +------------------------------------+   +----------------------------------+   |
+------------------------------------------|----------------------------------------+
                                           v
+-----------------------------------------------------------------------------------+
|                           REST API & PERSISTENCE LAYER                            |
|   +------------------------------------+   +----------------------------------+   |
|   | Multi-Threaded HTTP API (Port 8000)|   | SQLite Persistence Database      |   |
|   | /api/{health, dataset, predict...} |   | (results/experiments.db)         |   |
|   +------------------------------------+   +----------------------------------+   |
+------------------------------------------|----------------------------------------+
                                           v
+-----------------------------------------------------------------------------------+
|                               DATA PIPELINE (O1)                                  |
|   +-----------------------+     +------------------------+                        |
|   | Loader & Validator    | --> | Preprocessor (Frozen)  | (duration excluded)    |
|   | (bank/bank-full.csv)  |     | (64/16/20 Disjoint)    |                        |
|   +-----------------------+     +------------------------+                        |
+------------------------------------------|----------------------------------------+
                                           v
+-----------------------------------------------------------------------------------+
|                                 AUTOML ENGINES                                    |
|   +-----------------------------------+    +----------------------------------+   |
|   | O2: Reference Baseline (FLAML)    |    | O3: Multi-Fidelity Optimizer     |   |
|   | (Standard 60s, 120s, 300s budget) |    | (Successive Halving, eta=2)      |   |
|   +-----------------------------------+    +----------------------------------+   |
+------------------------------------------|----------------------------------------+
                                           v
+-----------------------------------------------------------------------------------+
|                       PARETO SELECTION & EXPLAINABILITY (O4)                      |
|   +-----------------------------------+    +----------------------------------+   |
|   | Constrained Pareto Frontier       |    | Model Explainability             |   |
|   | (Knee-Point, Rejection Audit)     |    | (Permutation, Ablation, Slices)  |   |
|   +-----------------------------------+    +----------------------------------+   |
+-----------------------------------------------------------------------------------+
```

---

## 4. Source-to-Claim Traceability Matrix

| Claim / Specification Requirement | Source Implementation | Test Verification File | Status |
| :--- | :--- | :--- | :--- |
| **Semicolon parsing & literal 'unknown'** | [`src/data/loader.py`](file:///c:/bank+marketing/src/data/loader.py) | `tests/test_data.py` | **VERIFIED** |
| **Schema validation & domain constraints** | [`src/data/validator.py`](file:///c:/bank+marketing/src/data/validator.py) | `tests/test_data.py` | **VERIFIED** |
| **Stratified 64/16/20 disjoint partitioning** | [`src/data/splitter.py`](file:///c:/bank+marketing/src/data/splitter.py) | `tests/test_split.py` | **VERIFIED** |
| **Leakage prevention (`duration` dropped)** | [`src/data/preprocessing.py`](file:///c:/bank+marketing/src/data/preprocessing.py) | `tests/test_preprocessing.py` | **VERIFIED** |
| **FLAML reference baseline pipeline** | [`src/experiments/baseline.py`](file:///c:/bank+marketing/src/experiments/baseline.py) | `tests/test_baseline.py` | **VERIFIED** |
| **Multi-fidelity Successive Halving** | [`src/optimization/successive_halving.py`](file:///c:/bank+marketing/src/optimization/successive_halving.py) | `tests/test_multifidelity.py` | **VERIFIED** |
| **Constrained Pareto frontier extraction** | [`src/optimization/pareto.py`](file:///c:/bank+marketing/src/optimization/pareto.py) | `tests/test_multifidelity.py` | **VERIFIED** |
| **Knee-point multi-objective selection** | [`src/optimization/pareto.py`](file:///c:/bank+marketing/src/optimization/pareto.py) | `tests/test_multifidelity.py` | **VERIFIED** |
| **Expected Calibration Error (10 bins)** | [`src/metrics/calibration.py`](file:///c:/bank+marketing/src/metrics/calibration.py) | `tests/test_metrics.py` | **VERIFIED** |
| **Validation-derived thresholding** | [`src/experiments/explainability.py`](file:///c:/bank+marketing/src/experiments/explainability.py) | `tests/test_predict_customer.py` | **VERIFIED** |
| **Demographic condition-wise slices** | [`src/metrics/slices.py`](file:///c:/bank+marketing/src/metrics/slices.py) | `tests/test_slices.py` | **VERIFIED** |
| **Linear TDP energy & carbon proxy** | [`src/optimization/pareto.py`](file:///c:/bank+marketing/src/optimization/pareto.py) | `tests/test_telemetry.py` | **VERIFIED** |
| **SQLite database persistence** | [`src/db/database.py`](file:///c:/bank+marketing/src/db/database.py) | `tests/test_database.py` | **VERIFIED** |
| **REST API Server & Endpoints** | [`src/api/server.py`](file:///c:/bank+marketing/src/api/server.py) | `tests/test_api.py` | **VERIFIED** |
| **12-Section Responsive Dashboard** | [`src/web/index.html`](file:///c:/bank+marketing/src/web/index.html) | `tests/test_api.py` | **VERIFIED** |
| **Acceptance Criteria AC-1 to AC-4** | [`src/experiments/acceptance.py`](file:///c:/bank+marketing/src/experiments/acceptance.py) | `tests/test_acceptance_and_negative.py` | **VERIFIED** |
| **Mandatory Negative Tests NT-1 to NT-6** | [`src/experiments/acceptance.py`](file:///c:/bank+marketing/src/experiments/acceptance.py) | `tests/test_acceptance_and_negative.py` | **VERIFIED** |

---

## 5. Scope & Honest Technical Limitations

- **Dataset Boundary:** Evaluated on the UCI Bank Marketing benchmark (`bank/bank-full.csv`, 45,211 rows). Conclusions are validated for tabular telemarketing pre-contact prediction; universal generalization to time-series, text, or vision domains is explicitly out of scope.
- **Hardware Energy Telemetry:** Running on Windows without hardware RAPL counters. Energy in Joules and carbon in grams are transparently declared as model-derived software proxies, not direct physical electricity measurements.
- **Explainability:** Single-customer explanations use local feature perturbation ablation on encoded features. This measures local sensitivity, not causal proof.
