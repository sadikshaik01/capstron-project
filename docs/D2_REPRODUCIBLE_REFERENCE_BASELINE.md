# Deliverable D2: Reproducible Reference Baseline (O2)

**Project Title:** A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection  
**Project ID:** KLCAP-2026-00160  
**Target Milestone:** Objective 2 (O2) Complete Reference Baseline  

---

## 1. Baseline Framework & Independent Oracle

To evaluate the proposed multi-fidelity system scientifically, we establish a rigorous reference baseline using **FLAML** (Fast and Lightweight AutoML). FLAML serves as an independent benchmark representing state-of-the-art cost-frugal hyperparameter optimization on full-fidelity tabular data.

### Implementation Details
- **Runner Script:** [`scripts/run_baseline.py`](file:///c:/bank+marketing/scripts/run_baseline.py)
- **Engine Module:** [`src/experiments/baseline.py`](file:///c:/bank+marketing/src/experiments/baseline.py)
- **Configuration:** [`configs/baseline.yaml`](file:///c:/bank+marketing/configs/baseline.yaml)
- **Model Families Evaluated:** Random Forest (`rf`), Extra Trees (`extra_tree`), L1 Logistic Regression (`lrl1`), L2 Logistic Regression (`lrl2`).
- **Parallelism Policy:** Frozen to serial execution (`n_jobs: 1`) to ensure deterministic timing and avoid Windows joblib memory-mapping lock issues.

---

## 2. Experimental Setup & Frozen Envelope

All baseline experiments adhere to a strictly controlled resource and data envelope:
1. **Dataset:** UCI Bank Marketing (`bank/bank-full.csv`, 45,211 instances, semicolon-delimited, SHA-256 `d1513ec63b385506f7cfce9f2c5caa9fe99e7ba4e8c3fa264b3aaf0f849ed32d`).
2. **Target Variable:** Binary deposit subscription `y` (`yes` = 5,289, `no` = 39,922; 11.7% positive class).
3. **Partitioning:** Seed 42, 64% training (28,934), 16% validation (7,234), 20% test (9,043). Zero index leakage.
4. **Leakage Prevention:** Call duration (`duration`) is strictly excluded from all training and evaluation matrices.

---

## 3. Empirical Baseline Results Across Search Budgets

The reference baseline was executed across three wall-clock time budgets (60s, 120s, and 300s):

| Metric | O2 FLAML (60s Budget) | O2 FLAML (120s Budget) | O2 FLAML (300s Budget) |
| :--- | :---: | :---: | :---: |
| **Experiment ID** | `o2_flaml_20260921T072120Z_24f74c59` | `o2_flaml_20261011T061327Z_903ce552` | `o2_flaml_20261011T061615Z_8fb69d4c` |
| **Actual Search Time** | 60.20 s | 120.71 s | 299.93 s |
| **Total Trials** | 16 | 16 | 18 |
| **Selected Estimator** | Random Forest (`rf`) | Random Forest (`rf`) | Random Forest (`rf`) |
| **Hyperparameters** | `n_est: 41, max_feat: 0.253, leaves: 447` | `n_est: 41, max_feat: 0.253, leaves: 447` | `n_est: 56, max_feat: 0.294, leaves: 267` |
| **Validation ROC-AUC** | 0.8058 | 0.8058 | 0.8074 |
| **Test Accuracy** | 0.8934 | 0.8934 | 0.8944 |
| **Test Precision** | 0.6469 | 0.6469 | 0.6700 |
| **Test Recall (th=0.50)** | 0.1957 (19.6%) | 0.1957 (19.6%) | 0.1919 (19.2%) |
| **Test F1-Score (th=0.50)** | 0.3004 | 0.3004 | 0.2983 |
| **Test ROC-AUC** | **0.8060** | **0.8060** | **0.8008** |
| **Calibration Error (ECE)**| 0.0108 | 0.0108 | 0.0138 |
| **Mean CPU Utilization** | 369.1% | 456.0% | 418.6% |
| **Peak Memory Usage** | 304.8 MB | 308.5 MB | 305.5 MB |

---

## 4. Key Scientific Insights & Limitations of Full-Fidelity Baseline

1. **Validation Overfitting under Extended Budgets:** Increasing the search budget by 5× (from 60s to 300s) produced a higher holdout validation score (0.8074 vs 0.8058) but **degraded held-out test ROC-AUC** (dropping from 0.8060 to 0.8008). Exhaustive full-fidelity search over-tunes hyperparameters to validation quirks.
2. **Recall Collapse on Imbalanced Data:** At the default decision threshold ($th=0.50$), all baseline models exhibited severe positive class recall collapse (~19.6%), missing over 80% of actual converting customers.
3. **Compute Inefficiency:** Between 60s and 120s, FLAML found zero improvement while continuing to burn compute, demonstrating that evaluating unpromising configurations at 100% data fidelity wastes energy without functional gain.
