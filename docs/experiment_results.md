# Experiment Results & Empirical Benchmarks

## 1. Summary of Executed Benchmark Experiments

All experiments were executed on the primary UCI Bank Marketing dataset (`bank/bank-full.csv`, 45,211 rows) using deterministic 64/16/20 stratified partitioning (Train: 28,934, Val: 7,234, Test: 9,043) with the `duration` feature excluded to prevent pre-contact leakage.

| Metric | FLAML Baseline (60s) | FLAML Baseline (120s) | FLAML Baseline (300s) | Proposed Multi-Fidelity (60s Budget) |
| :--- | :--- | :--- | :--- | :--- |
| **Experiment ID** | `o2_flaml_20260921T072120Z_24f74c59` | `o2_flaml_20261011T061327Z_903ce552` | `o2_flaml_20261011T061615Z_8fb69d4c` | `o3_multifidelity_20261011T064029Z_a3d7789e` |
| **Search Paradigm** | BlendSearch / CFO | BlendSearch / CFO | BlendSearch / CFO | Successive Halving + Early Stopping |
| **Configured Budget** | 60.0 s | 120.0 s | 300.0 s | 60.0 s |
| **Actual Search Runtime** | 60.201 s | 120.708 s | 299.934 s | **14.785 s** (Search finished early) |
| **Explored Trials** | 16 | 16 | 18 | **22 evaluations (4 rungs)** |
| **Selected Model Family** | Random Forest (`rf`) | Random Forest (`rf`) | Random Forest (`rf`) | Random Forest (`rf`) |
| **Best Hyperparameters** | `n_est=41, leaves=447` | `n_est=41, leaves=447` | `n_est=56, leaves=267` | `n_est=30, depth=19, leaf=4` |
| **Selection Criterion** | Validation ROC-AUC | Validation ROC-AUC | Validation ROC-AUC | Constrained Pareto Knee-Point |
| **Validation ROC-AUC** | 0.80581 | 0.80581 | 0.80736 | 0.79480 |
| **Held-Out Test ROC-AUC** | **0.80601** | **0.80601** | **0.80079** | **0.79715** |
| **Held-Out Test Accuracy** | 0.89340 | 0.89340 | 0.89439 | **0.89583** |
| **Held-Out Test Precision**| 0.64687 | 0.64687 | 0.66997 | 0.64948 |
| **Held-Out Test Recall (th=0.5)** | 0.19565 | 0.19565 | 0.19187 | 0.23819 |
| **Held-Out Test F1 (th=0.5)** | 0.30044 | 0.30044 | 0.29831 | 0.34855 |
| **Optimal Thresh Recall** | *N/A (Fixed 0.5)* | *N/A (Fixed 0.5)* | *N/A (Fixed 0.5)* | **0.47448 (+142% vs baseline)** |
| **Optimal Thresh F1** | *N/A (Fixed 0.5)* | *N/A (Fixed 0.5)* | *N/A (Fixed 0.5)* | **0.47673 (+58% vs baseline)** |
| **Calibration Error (ECE)** | 0.01082 | 0.01082 | 0.01380 | 0.01408 |
| **Mean CPU Utilization** | 369.06% | 456.00% | 418.56% | 349.30% |
| **Peak RAM RSS** | 304.84 MB | 308.48 MB | 305.49 MB | 229.20 MB |
| **Energy Proxy (Est.)** | Hardware unmeasured | Hardware unmeasured | Hardware unmeasured | 19.62 Joules (CPU TDP model) |
| **Carbon Proxy (Est.)** | Hardware unmeasured | Hardware unmeasured | Hardware unmeasured | 0.00259 g CO2 |

---

## 2. In-Depth Technical Analysis

### A. Budget Sensitivity in the Baseline
- Increasing the baseline budget from 60s to 120s yielded identical final configurations (`rf` with 41 estimators) because the search reached a local optimum early.
- Increasing the budget to 300s explored 18 configurations and slightly increased validation ROC-AUC from 0.8058 to 0.8074, but held-out test ROC-AUC decreased from 0.8060 to 0.8008, illustrating mild validation overfitting under extended unconstrained tuning.

### B. Impact of Multi-Fidelity Optimization & Early Stopping
- **Fidelity Progression**: In the proposed optimizer, 12 candidate configurations were evaluated at minimum fidelity (12.5% training data). Half (6 candidates) were terminated early based on validation loss, saving substantial compute.
- **Rung Breakdown**:
  - Rung 1 (12.5% data): 12 evaluated -> 6 promoted, 6 stopped early.
  - Rung 2 (25.0% data): 6 evaluated -> 3 promoted, 3 stopped early.
  - Rung 3 (50.0% data): 3 evaluated -> 1 promoted, 2 stopped early.
  - Rung 4 (100.0% data): 1 evaluated -> 1 selected.
- **Efficiency**: Total exploration of 22 multi-fidelity configurations took only **14.78 seconds**, compared to 60.2 seconds for 16 full-fidelity trials in FLAML.

### C. Addressing the Low Positive-Class Recall Problem
- In the baseline, telemarketing deposit subscriptions (`y='yes'`) suffered from very low recall (19.57%) due to the severe 88.3% / 11.7% class imbalance under the arbitrary 0.50 decision threshold.
- The proposed framework optimizes the decision threshold on the validation split (selecting $th^* = 0.2591$). When evaluated on the held-out test split, test recall increased from **19.57% to 47.45%**, and test F1 increased from **0.3004 to 0.4767**, while strictly preserving zero test-label leakage.
