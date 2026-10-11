# Experiment Results & Empirical Benchmarks

## 1. Summary of Executed Benchmark Experiments

All experiments were executed on the primary UCI Bank Marketing dataset (`bank/bank-full.csv`, 45,211 rows) using deterministic 64/16/20 stratified partitioning (Train: 28,934, Val: 7,234, Test: 9,043) with the `duration` feature excluded to prevent pre-contact leakage.

| Metric | FLAML Baseline (60s) | FLAML Baseline (120s) | FLAML Baseline (300s) | Proposed Multi-Fidelity (60s Budget) |
| :--- | :--- | :--- | :--- | :--- |
| **Experiment ID** | `o2_flaml_20260921T072120Z_24f74c59` | `o2_flaml_20261011T061327Z_903ce552` | `o2_flaml_20261011T061615Z_8fb69d4c` | `o3_multifidelity_20261011T064029Z_a3d7789e` |
| **Search Paradigm** | BlendSearch / CFO | BlendSearch / CFO | BlendSearch / CFO | Successive Halving + Early Stopping |
| **Configured Budget** | 60.0 s | 120.0 s | 300.0 s | 60.0 s |
| **Actual Search Runtime** | 60.201 s | 120.708 s | 299.934 s | **14.785 s** (Completed early) |
| **Explored Trials** | 16 | 16 | 18 | **22 evaluations (4 rungs)** |
| **Selected Model Family** | Random Forest (`rf`) | Random Forest (`rf`) | Random Forest (`rf`) | Random Forest (`rf`) |
| **Best Hyperparameters** | `n_est=41, leaves=447` | `n_est=41, leaves=447` | `n_est=56, leaves=267` | `n_est=30, depth=19, leaf=4` |
| **Selection Criterion** | Validation ROC-AUC | Validation ROC-AUC | Validation ROC-AUC | Constrained Pareto Knee-Point |
| **Validation ROC-AUC** | 0.80581 | 0.80581 | 0.80736 | 0.79480 |
| **Held-Out Test ROC-AUC** | **0.80601** | **0.80601** | **0.80079** | **0.79715** (Trades -0.0089 AUC) |
| **Held-Out Test Accuracy** | 0.89340 | 0.89340 | 0.89439 | **0.89583** |
| **Held-Out Test Precision (th=0.50)** | 0.64687 | 0.64687 | 0.66997 | 0.64948 |
| **Default Threshold (th=0.50) Recall** | 0.19565 (19.57%) | 0.19565 (19.57%) | 0.19187 (19.19%) | 0.23819 (23.82%) |
| **Default Threshold (th=0.50) F1** | 0.30044 | 0.30044 | 0.29831 | 0.34855 |
| **Optimal Val Threshold ($th^*$)** | $th^* = 0.1864$ | $th^* = 0.1864$ | $th^* = 0.1864$ | $th^* = 0.2591$ |
| **Optimized Threshold Test Recall** | **0.56144 (56.14%)** | **0.56144 (56.14%)** | 0.55009 (55.01%) | **0.47448 (47.45%)** |
| **Optimized Threshold Test F1** | **0.49383** | **0.49383** | 0.48912 | **0.47673** |
| **Calibration Error (ECE)** | **0.01082** | **0.01082** | 0.01380 | 0.01408 |
| **Mean CPU Utilization** | 369.06% | 456.00% | 418.56% | 349.30% |
| **Peak RAM RSS** | 304.84 MB | 308.48 MB | 305.49 MB | **229.20 MB** (-24.8% memory) |
| **Energy Consumption** | Direct hardware unsupported | Direct hardware unsupported | Direct hardware unsupported | 19.62 J (TDP model proxy) |
| **Carbon Footprint** | Direct hardware unsupported | Direct hardware unsupported | Direct hardware unsupported | 0.00259 g CO2 (Proxy estimate) |

---

## 2. In-Depth Technical Analysis

### A. Controlled Baseline versus Multi-Fidelity Comparison & Trade-off
- **ROC-AUC vs. Compute Trade-off**: The FLAML 60s baseline achieved a test ROC-AUC of **0.80601**, while the proposed multi-fidelity optimizer achieved **0.79715**. The proposed method trades a small amount of ROC-AUC (-0.00886, or 1.1%) in exchange for substantial reductions in search cost:
  - **Search Runtime**: Reduced from **60.201 s** to **14.785 s** (a **75.4% reduction** in search time).
  - **Memory Footprint**: Peak RAM RSS reduced from **304.84 MB** to **229.20 MB** (a **24.8% reduction**).
- **Multi-Fidelity Search Progression**: The Successive Halving controller evaluated 12 candidates at Rung 1 (12.5% data), terminating half early. Across 4 rungs, 22 evaluations were conducted in 14.785s before exhausting candidate progression, whereas FLAML spent 60.201s for 16 trials.
- **Fairness Principle**: Multi-fidelity is **not** claimed to be superior on every metric; it provides an efficient Pareto knee-point solution when computational and memory budgets are tightly constrained.

### B. Decision Threshold Optimization: Dual-Model Audit
- **Protocol**: Decision thresholds were determined exclusively on the validation partition ($X_{val}, y_{val}$) by optimizing validation F1-score across 100 threshold candidates, and evaluated strictly once on the held-out test partition ($X_{test}, y_{test}$).
- **Default vs. Optimal Comparison**:
  - Under the arbitrary **default threshold ($th=0.50$)**, both models suffer from low recall due to the 88.3%/11.7% class imbalance: FLAML baseline recall is **19.57%** (F1 0.3004), while multi-fidelity recall is **23.82%** (F1 0.3486).
  - When tuned via **validation-derived optimal thresholds**, both models show significant recall recovery:
    - FLAML baseline ($th^* = 0.1864$) achieves test recall of **56.14%** and F1 of **0.4938**.
    - Multi-fidelity ($th^* = 0.2591$) achieves test recall of **47.45%** and F1 of **0.4767**.
- **Correction of Previous Claim**: Threshold optimization benefits *both* models. At optimal thresholds, the baseline achieves higher test recall (56.14% vs 47.45%) and higher F1 (0.4938 vs 0.4767). Multi-fidelity does **not** achieve superior recall over baseline when both models are tuned under the same validation threshold optimization protocol.

### C. Energy and Carbon Accounting Audit & Limitations
- **Hardware Accounting Audit**: Direct hardware energy counters (such as Intel RAPL or AMD Energy Driver) are unavailable in the standard Windows user-space execution environment. Consequently, energy is reported honestly as unsupported rather than fabricated.
- **Proxy Model**: The reported 19.62 Joules and 0.00259 g CO2 for multi-fidelity are **proxy estimates** derived from a linear thermal design power (TDP) model ($P_{idle} = 15W, P_{max} = 65W$) and regional carbon grid intensity ($475 \text{ g CO}_2/\text{kWh}$).
- **CPU Normalization Correction**: In multi-core systems, `psutil` reports CPU percentages exceeding 100% (e.g. 349.3% across multi-threaded operations). To prevent multi-core usage from artificially saturating power at 100% TDP, utilization is normalized by the logical core count: $\text{cpu\_fraction} = \text{mean\_cpu\_percent} / (100.0 \times \text{logical\_cpu\_count})$.
- **Limitations**: Modeled proxy numbers do not capture DRAM power, dynamic voltage/frequency scaling (DVFS), or motherboard peripherals, and must not be cited as empirical hardware meter readings.
