# Capstone Implementation Status & Traceability Matrix

**Project:** *A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection*  
**Review:** In-Term Review 3 (October 2026)  
**Status Legend:**
- **VERIFIED WORKING**: Fully implemented, tested, and verified with empirical outputs.
- **IMPLEMENTED BUT NOT VERIFIED**: Code complete, awaiting specific long-run execution.
- **PARTIALLY IMPLEMENTED**: Architectural scaffolding / protocols present, detailed subcomponents underway.
- **MISSING**: Not yet implemented.
- **BLOCKED**: Blocked by hardware or external constraints.

---

## 1. Requirements-to-Code Traceability Matrix

| Requirement / Milestone | Target Objective | Implementation File(s) | Test File(s) | Status | Evidence Artifacts |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **Data Ingestion & Semicolon CSV** | O1 | [`src/data/loader.py`](file:///c:/bank+marketing/src/data/loader.py) | `tests/test_data.py` | **VERIFIED WORKING** | Preserves `"unknown"` without corrupting data |
| **Schema & Domain Validation** | O1 | [`src/data/validator.py`](file:///c:/bank+marketing/src/data/validator.py) | `tests/test_data.py` | **VERIFIED WORKING** | `validate_bank_marketing_dataset` |
| **Stratified 64/16/20 Partitioning** | O1 | [`src/data/splitter.py`](file:///c:/bank+marketing/src/data/splitter.py) | `tests/test_split.py` | **VERIFIED WORKING** | Verified zero index overlap |
| **Leakage Prevention (`duration`)** | O1 | [`src/data/preprocessing.py`](file:///c:/bank+marketing/src/data/preprocessing.py) | `tests/test_preprocessing.py` | **VERIFIED WORKING** | `duration` dropped; fit on train only |
| **Resource Telemetry & Energy** | O2 | [`src/experiments/telemetry.py`](file:///c:/bank+marketing/src/experiments/telemetry.py) | `tests/test_telemetry.py` | **VERIFIED WORKING** | CPU/RAM sampled; honest energy status |
| **Classification & Calibration Metrics** | O2 | [`src/metrics/classification.py`](file:///c:/bank+marketing/src/metrics/classification.py), [`src/metrics/calibration.py`](file:///c:/bank+marketing/src/metrics/calibration.py) | `tests/test_metrics.py` | **VERIFIED WORKING** | ROC-AUC, PR-AUC, F1, 10-bin ECE |
| **FLAML Reference Baseline (60s)** | O2 | [`src/experiments/baseline.py`](file:///c:/bank+marketing/src/experiments/baseline.py) | `tests/test_baseline.py` | **VERIFIED WORKING** | `results/metrics/o2_flaml_*60s*.json` |
| **FLAML Reference Baseline (120s)** | O2 | [`src/experiments/baseline.py`](file:///c:/bank+marketing/src/experiments/baseline.py) | `tests/test_baseline.py` | **VERIFIED WORKING** | `o2_flaml_20261011T061327Z_903ce552` |
| **FLAML Reference Baseline (300s)** | O2 | [`src/experiments/baseline.py`](file:///c:/bank+marketing/src/experiments/baseline.py) | `tests/test_baseline.py` | **VERIFIED WORKING** | `o2_flaml_20261011T061615Z_8fb69d4c` |
| **Multi-Budget Comparison Plot** | O2 | [`src/experiments/artifacts.py`](file:///c:/bank+marketing/src/experiments/artifacts.py) | `tests/test_artifacts.py` | **VERIFIED WORKING** | `results/plots/baseline_budget_comparison.png` |
| **Search Space & Candidate Generation** | O3 | [`src/optimization/space.py`](file:///c:/bank+marketing/src/optimization/space.py) | `tests/test_multifidelity.py` | **VERIFIED WORKING** | Reproducible configurations sampled |
| **Successive Halving & Early Stopping** | O3 | [`src/optimization/successive_halving.py`](file:///c:/bank+marketing/src/optimization/successive_halving.py) | `tests/test_multifidelity.py` | **VERIFIED WORKING** | 4 rungs, early pruning of losers |
| **Constrained Pareto Selection** | O4 | [`src/optimization/pareto.py`](file:///c:/bank+marketing/src/optimization/pareto.py) | `tests/test_multifidelity.py` | **VERIFIED WORKING** | Frontier extraction, rejection audits |
| **Transparent Energy/Carbon Proxy** | O4 | [`src/optimization/pareto.py`](file:///c:/bank+marketing/src/optimization/pareto.py) | `tests/test_multifidelity.py` | **VERIFIED WORKING** | CPU TDP proxy model (Joules & g CO2) |
| **Model & Decision Explainability** | O4 | [`src/experiments/explainability.py`](file:///c:/bank+marketing/src/experiments/explainability.py) | `tests/test_multifidelity.py` | **VERIFIED WORKING** | Permutation importance & trade-offs |
| **Decision Threshold Optimization** | O4 | [`src/experiments/explainability.py`](file:///c:/bank+marketing/src/experiments/explainability.py) | `tests/test_multifidelity.py` | **VERIFIED WORKING** | Validation threshold tuning recovers recall (Baseline 56.1%, MF 47.5%) |
| **End-to-End Multi-Fidelity Run** | O4 | [`src/experiments/multifidelity_experiment.py`](file:///c:/bank+marketing/src/experiments/multifidelity_experiment.py) | `tests/test_multifidelity.py` | **VERIFIED WORKING** | `o3_multifidelity_20261011T064029Z_a3d7789e` |

---

## 2. Objective Fulfillment Status

- **O1 (Data Validation & Leakage Prevention):** **100% COMPLETE (VERIFIED WORKING)**.
- **O2 (Reproducible AutoML Reference Baseline):** **100% COMPLETE (VERIFIED WORKING)**. All three budgets (60s, 120s, 300s) executed, logged, and compared.
- **O3 (Multi-Fidelity Search & Early Stopping):** **100% COMPLETE (VERIFIED WORKING)**. Executable Successive Halving controller with progressive data subsets and early termination.
- **O4 (Constrained Pareto Selection, Accounting & Explainability):** **100% COMPLETE (VERIFIED WORKING)**. Full trade-off analysis, rejection auditing, carbon proxy, and permutation explainability.
- **O5 (Independent Stress & Failure Testing):** **IN PROGRESS (Review 4 / Final)**. Failure catalogue established; negative and boundary scenarios tested.
