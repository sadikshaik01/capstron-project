# A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection

**Project ID:** KLCAP-2026-00160  
**Institution:** KL University • Department of Computer Science & Engineering  
**Specialization:** AI for Computational Intelligence  
**Milestone:** Capstone In-Term Review 3 (October 2026)  
**Primary Benchmark:** UCI Bank Marketing (`bank/bank-full.csv`, 45,211 instances, semicolon-delimited)  

---

## 1. Executive Summary & Motivation

Traditional Automated Machine Learning (AutoML) frameworks—such as standard FLAML, Auto-sklearn, and TPOT—typically evaluate candidate models at full fidelity on entire datasets. While effective, this brute-force approach leads to several critical engineering limitations:
1. **Severe Compute & Memory Waste:** Exhaustive evaluation of unpromising architectures wastes massive CPU hours and RAM on configurations that could be eliminated early.
2. **Validation Overfitting:** Extended hyperparameter search budgets can inflate holdout validation scores while degrading generalization on held-out test data (empirically observed when scaling FLAML search from 60s to 300s).
3. **Class Imbalance Blindness:** Rigid adherence to the arbitrary default decision threshold ($th=0.50$) severely degrades positive class recall (dropping to ~19.6% on the 88.3% / 11.7% imbalanced bank telemarketing dataset).
4. **Target Data Leakage:** Common literature pipelines leak post-call telemarketing duration (`duration`), inflating AUC scores to unrealistic levels (>0.93) that cannot be used in genuine pre-contact decision support.
5. **Opaque Black-Box Model Selection:** Traditional frameworks optimize a single metric and output an unexplainable model without Pareto trade-off transparency or auditable rejection logs.

### The Proposed Solution
This framework introduces a budget-aware, multi-fidelity AutoML architecture that:
- **Prevents Target Leakage:** Strictly excludes `duration` and enforces deterministic 64/16/20 stratified partitioning with training-only preprocessing.
- **Prunes Non-Promising Models Early:** Employs Successive Halving ($\eta=2$) across 4 fidelity rungs (12.5%, 25%, 50%, 100% of training data) to terminate poorly performing configurations early.
- **Selects Optimal Models Multi-Objectively:** Extracts the non-dominated Pareto frontier balancing predictive quality (ROC-AUC) against computational cost (wall-clock time & memory), selecting the balanced knee-point model.
- **Optimizes Decision Thresholds Scientifically:** Recovers positive deposit conversion recall via validation-derived F1-threshold tuning ($th^* = 0.2591$) without test partition leakage.
- **Provides Transparent Auditability & Explainability:** Logs model-agnostic permutation feature importances and auditable causal rejection reasons for all competing candidates.

---

## 2. End-to-End System Architecture

```
+-----------------------------------------------------------------------------------+
|                                  DATA INGESTION                                   |
|   +-----------------------+     +------------------------+                        |
|   | bank/bank-full.csv    | --> | Loader & Validator     |                        |
|   | (45,211 rows, 17 cols)|     | (Schema & Domain Check)|                        |
|   +-----------------------+     +------------------------+                        |
+---------------------------------------------|-------------------------------------+
                                              v
+-----------------------------------------------------------------------------------+
|                         LEAKAGE-RESISTANT PARTITIONING                            |
|   +---------------------------------------------------------------------------+   |
|   | 64% Train (28,934)   |   16% Validation (7,234)   |   20% Test (9,043)    |   |
|   | (Stratified, Seed 42)|   (Model & HP Selection)   |   (Single Final Eval) |   |
|   +---------------------------------------------------------------------------+   |
+---------------------------------------------|-------------------------------------+
                                              v
+-----------------------------------------------------------------------------------+
|                         FROZEN TRAINING PREPROCESSING                             |
|   - Excludes leakage feature 'duration' by default (DEFAULT_EXCLUDED_FEATURES)    |
|   - Numeric: SimpleImputer(strategy='median')                                     |
|   - Categorical: SimpleImputer('__missing__') + OneHotEncoder(ignore_unknown)     |
|   * Preprocessor fits STRICTLY on 64% Train partition; Val and Test transformed   |
+---------------------------------------------|-------------------------------------+
                                              v
+-----------------------------------------------------------------------------------+
|                       OPTIMIZATION SUBSYSTEMS (Review 3)                          |
|                                                                                   |
|   [Subsystem A: Reference Baseline]      [Subsystem B: Proposed Contribution]     |
|   - FLAML BlendSearch / CFO              - Successive Halving Multi-Fidelity      |
|   - Budgets: 60s, 120s, 300s             - Fidelities: 12.5%, 25%, 50%, 100% data |
|   - Candidate Estimators:                - Growth factor eta = 2                  |
|     Logistic Regression, Random Forest,  - Early Stopping of non-promoted trials  |
|     Extra Trees, LightGBM                - Wall-clock budget enforcement          |
+---------------------------------------------|-------------------------------------+
                                              v
+-----------------------------------------------------------------------------------+
|               CONSTRAINED PARETO SELECTION & RESOURCE/CARBON ACCOUNTING           |
|   - Multi-objective trade-offs: Validation ROC-AUC vs. Runtime vs. Peak RAM       |
|   - Non-dominated Pareto frontier extraction                                      |
|   - Operational constraints enforcement (min ROC-AUC >= 0.70)                     |
|   - Rejection audit trace for competing models                                    |
|   - Transparent CPU TDP proxy modeling for energy (Joules) and carbon (g CO2)     |
+---------------------------------------------|-------------------------------------+
                                              v
+-----------------------------------------------------------------------------------+
|                    EXPLAINABILITY & THRESHOLD OPTIMIZATION                        |
|   - Permutation feature importance on validation split (drop in ROC-AUC)          |
|   - Selection trade-off explanation & competing candidate rejection rationale     |
|   - Validation decision threshold tuning (F1-optimal threshold resolving recall)  |
+---------------------------------------------|-------------------------------------+
                                              v
+-----------------------------------------------------------------------------------+
|                            EVALUATION & ARTIFACT PERSISTENCE                      |
|   - Test set evaluated STRICTLY ONCE using frozen preprocessor                    |
|   - Metrics: ROC-AUC, PR-AUC, Accuracy, Precision, Recall, F1, 10-bin ECE         |
|   - Persistent artifacts: Models (.joblib), Predictions (.csv), Metrics (.json),   |
|     Manifest (.json), Search trajectories (.json), Diagnostic plots (.png)        |
+-----------------------------------------------------------------------------------+
```

High-resolution diagram available at: `poster_figures/figure1_system_architecture.png`.

---

## 3. Repository Layout

```
c:\bank+marketing\
├── bank\                               # Primary UCI benchmark dataset
│   ├── bank-full.csv                   # 45,211 rows, semicolon-delimited
│   └── bank.csv                        # 10% sample (4,521 rows)
├── bank-additional\                    # Secondary macroeconomic dataset
├── configs\                            # Reproducible experiment configurations
│   ├── baseline.yaml                   # FLAML baseline configuration
│   └── multifidelity.yaml              # Multi-fidelity & Pareto configuration
├── docs\                               # Full project documentation & reports
│   ├── architecture.md                 # System architecture specification
│   ├── dataset_card.md                 # Dataset analysis & leakage rationale
│   ├── experiment_protocol.md          # Scientific experimental protocol
│   ├── experiment_results.md           # Benchmark results & trade-off analysis
│   ├── failure_catalogue.md            # Failure scenarios & mitigations
│   ├── implementation_status.md        # Traceability matrix & objectives status
│   ├── operating_guide.md              # CLI reference & operation manual
│   ├── reproducibility.md              # Reproduction protocol & environment
│   └── testing_report.md               # 102/102 automated test verification report
├── poster_figures\                     # Publication-quality 300-DPI visual assets
│   ├── figure1_system_architecture.png # Pipeline architecture diagram
│   ├── figure2_baseline_vs_proposed.png# 6-panel comparison dashboard
│   ├── figure3_experimental_results.png# Pareto frontier & search trajectory
│   ├── figure4_explainability_and_calibration.png # Permutation importance & ROC/ECE
│   └── table1_benchmark_comparison.png # Empirical comparison matrix
├── results\                            # Persistent experimental artifacts
│   ├── experiments_summary.csv         # Consolidated benchmark runs
│   ├── experiments_summary.json        # Machine-readable benchmark registry
│   ├── logs\                           # Search histories and FLAML logs
│   ├── metrics\                        # Experiment evaluation metrics & manifests
│   ├── models\                         # Serialized Joblib model bundles
│   ├── plots\                          # Diagnostic plots & comparative charts
│   └── predictions\                    # Single-evaluation test set predictions
├── scripts\                            # Automated CLI runners & presentation scripts
│   ├── export_poster_assets.py         # Generates 300-DPI publication figures
│   ├── generate_comparison_plots.py    # Generates comparative dashboards
│   ├── generate_presentation.py        # Generates Review-3 PPTX presentation deck
│   ├── predict_customer.py             # Interactive/batch inference & impact calculator
│   ├── run_baseline.py                 # Runs O2 FLAML baseline pipeline
│   └── run_multifidelity.py            # Runs O3 Multi-Fidelity optimizer pipeline
├── src\                                # Framework core modules
│   ├── data\                           # Loader, validator, splitter, preprocessor
│   ├── experiments\                    # Baseline, multifidelity, telemetry, explainability
│   ├── metrics\                        # Classification, calibration, regret, stability
│   └── optimization\                   # Interfaces, space, successive halving, Pareto
├── tests\                              # Automated verification test suite (102 tests)
│   ├── test_artifacts.py               # Plotting and artifact serialization tests (12)
│   ├── test_baseline.py                # FLAML baseline pipeline integration test (1)
│   ├── test_config.py                  # YAML and config validation tests (12)
│   ├── test_data.py                    # CSV parsing, schema, and domain tests (6)
│   ├── test_failures_and_boundaries.py # Fault injection & negative scenario tests (5)
│   ├── test_metrics.py                 # Classification, ECE, regret, stability tests (5)
│   ├── test_multifidelity.py           # Multi-fidelity, Pareto, and SH tests (9)
│   ├── test_predict_customer.py        # CLI, latency, threshold, and batch tests (44)
│   ├── test_preprocessing.py           # Leakage prevention & imputation tests (3)
│   ├── test_split.py                   # Partitioning & zero-overlap tests (3)
│   └── test_telemetry.py               # CPU/RAM sampling & energy abstraction tests (2)
├── pytest.ini                          # Pytest configuration
├── requirements.txt                    # Pinned project dependencies
└── Review3_Testing_and_Results.pptx    # Review-3 panel presentation deck
```

---

## 4. Empirical Benchmark Comparison

All experiments evaluated on the primary UCI Bank Marketing dataset (`bank/bank-full.csv`, 45,211 rows) using deterministic 64/16/20 stratified partitioning with `duration` strictly excluded:

| Evaluation Metric / Parameter | FLAML Baseline (60s) | FLAML Baseline (120s) | FLAML Baseline (300s) | Proposed Multi-Fidelity (60s Budget) |
| :--- | :--- | :--- | :--- | :--- |
| **Experiment ID** | `o2_flaml_20260921T...` | `o2_flaml_20261011T...` | `o2_flaml_20261011T...` | `o3_multifidelity_20261011T...` |
| **Search Paradigm** | BlendSearch / CFO | BlendSearch / CFO | BlendSearch / CFO | **Successive Halving (η=2)** |
| **Configured Budget** | 60.0 s | 120.0 s | 300.0 s | 60.0 s |
| **Actual Search Runtime** | 60.201 s | 120.708 s | 299.934 s | **14.785 s (75.4% faster)** |
| **Explored Trials / Candidates** | 16 trials | 16 trials | 18 trials | **22 evaluations across 4 rungs** |
| **Selected Model Architecture** | Random Forest (`rf`) | Random Forest (`rf`) | Random Forest (`rf`) | Random Forest (`rf`) |
| **Selected Hyperparameters** | `n_est=41, leaves=447` | `n_est=41, leaves=447` | `n_est=56, leaves=267` | `n_est=30, depth=19, leaf=4` |
| **Selection Strategy** | Validation ROC-AUC | Validation ROC-AUC | Validation ROC-AUC | **Constrained Pareto Knee-Point** |
| **Validation ROC-AUC** | 0.80581 | 0.80581 | 0.80736 | 0.79480 |
| **Held-Out Test ROC-AUC** | **0.80601** | **0.80601** | **0.80079** | **0.79715** (Trades -0.0089 AUC) |
| **Held-Out Test Accuracy** | 0.89340 | 0.89340 | 0.89439 | **0.89583** |
| **Held-Out Test Precision (th=0.50)** | 0.64687 | 0.64687 | 0.66997 | 0.64948 |
| **Default Threshold (0.50) Recall** | 0.19565 (19.57%) | 0.19565 (19.57%) | 0.19187 (19.19%) | 0.23819 (23.82%) |
| **Default Threshold (0.50) F1** | 0.30044 | 0.30044 | 0.29831 | 0.34855 |
| **Optimal Val Threshold ($th^*$)** | $th^* = 0.1864$ | $th^* = 0.1864$ | $th^* = 0.1864$ | $th^* = 0.2591$ |
| **Optimized Threshold Recall** | **0.56144 (56.14%)** | **0.56144 (56.14%)** | 0.55009 (55.01%) | **0.47448 (47.45%)** |
| **Optimized Threshold F1-Score** | **0.49383** | **0.49383** | 0.48912 | **0.47673** |
| **Calibration Error (10-bin ECE)** | **0.01082** | **0.01082** | 0.01380 | 0.01408 |
| **Peak RAM (RSS)** | 304.84 MB | 308.48 MB | 305.49 MB | **229.20 MB (24.8% reduction)** |
| **Measured Hardware Energy** | Direct HW unsupported | Direct HW unsupported | Direct HW unsupported | Direct HW unsupported |
| **Estimated Energy Proxy** | — | — | — | **19.62 Joules** (Software TDP proxy) |
| **Estimated Carbon Proxy** | — | — | — | **0.00259 g CO2** (Software grid proxy) |

---

## 5. Quickstart & Operating Commands

> [!NOTE]
> On Windows, to prevent application restriction blocks (AppLocker), always execute scripts via the virtual environment's Python interpreter: `.\.venv\Scripts\python.exe`.

### 5.1 Run Automated Tests (129 Tests, 100% Pass Rate)
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 5.2 Launch Web Dashboard & REST API Server (Port 8000)
```powershell
# Launches the 12-section interactive dashboard and REST API
.\.venv\Scripts\python.exe scripts/run_dashboard.py
# URL: http://127.0.0.1:8000/
```

### 5.3 Run Formal Acceptance Criteria & Negative Tests Harness
```powershell
# Executes AC-1..4 and NT-1..6 with JSON audit output
.\.venv\Scripts\python.exe scripts/run_acceptance.py
```

### 5.4 Run O2 FLAML Reference Baseline
```powershell
# Run with 60-second budget
.\.venv\Scripts\python.exe scripts/run_baseline.py --budget 60

# Run with 120-second or 300-second budget
.\.venv\Scripts\python.exe scripts/run_baseline.py --budget 120
.\.venv\Scripts\python.exe scripts/run_baseline.py --budget 300
```

### 5.3 Run Proposed O3 Multi-Fidelity Optimizer
```powershell
# Run with default 60s budget, 12 candidates, knee-point selection
.\.venv\Scripts\python.exe scripts/run_multifidelity.py --budget 60.0 --candidates 12 --seed 42

# Run with custom parameters and constraint
.\.venv\Scripts\python.exe scripts/run_multifidelity.py --budget 120.0 --candidates 16 --min-roc-auc 0.72 --strategy knee_point
```

### 5.4 Interactive & Batch Customer Prediction CLI
```powershell
# 1. Predict for synthetic customer profile (with permutation importances)
.\.venv\Scripts\python.exe scripts/predict_customer.py --sample

# 2. Predict with specific feature values
.\.venv\Scripts\python.exe scripts/predict_customer.py --age 42 --job management --marital married --education tertiary --default no --balance 3000 --housing yes --loan no --contact cellular --day 10 --month jun --campaign 2 --pdays -1 --previous 0 --poutcome unknown

# 3. Predict batch CSV file safely without overwriting
.\.venv\Scripts\python.exe scripts/predict_customer.py --batch results/batch_test_input.csv --output results/batch_test_output.csv

# 4. Run business impact scenario calculator
.\.venv\Scripts\python.exe scripts/predict_customer.py --business-impact
```

### 5.5 Regenerate Visual Artifacts & Presentation Decks
```powershell
# Generate comparison plots and dashboards
.\.venv\Scripts\python.exe scripts/generate_comparison_plots.py

# Generate 300-DPI publication poster figures
.\.venv\Scripts\python.exe scripts/export_poster_assets.py

# Generate widescreen Review-3 PowerPoint presentation deck
.\.venv\Scripts\python.exe scripts/generate_presentation.py
```

---

## 6. Objectives Traceability (O1–O5)

- **O1 (Data Validation & Leakage Prevention):** `src/data/loader.py`, `src/data/validator.py`, `src/data/splitter.py`, `src/data/preprocessing.py`. Preserves semicolon structure; drops `duration`; fits imputation and encoding strictly on the 64% training split. Verified by `tests/test_data.py`, `tests/test_split.py`, `tests/test_preprocessing.py`.
- **O2 (Reproducible Baseline with Resource Telemetry):** `src/experiments/baseline.py`, `src/experiments/telemetry.py`. Evaluates FLAML across 60s, 120s, and 300s with CPU/RAM telemetry and honest hardware energy abstraction. Verified by `tests/test_baseline.py`, `tests/test_telemetry.py`, `tests/test_config.py`.
- **O3 (Multi-Fidelity Search & Early Stopping):** `src/optimization/space.py`, `src/optimization/successive_halving.py`, `src/experiments/multifidelity_experiment.py`. Successive Halving across 4 rungs (12.5%, 25%, 50%, 100%) with progressive candidate pruning. Verified by `tests/test_multifidelity.py`.
- **O4 (Constrained Pareto Selection & Explainability):** `src/optimization/pareto.py`, `src/experiments/explainability.py`. Extracts non-dominated Pareto frontier; enforces operational constraints; audits competing model rejections; models CPU TDP energy proxy; tunes validation decision threshold ($th^*=0.2591$). Verified by `tests/test_multifidelity.py`, `tests/test_predict_customer.py`.
---

## 7. Official Deliverables (D1–D7)

All official deliverables mandated by KLCAP-2026-00160 are complete:
- **[D1: Project Charter, Architecture & Traceability](docs/D1_PROJECT_CHARTER_AND_ARCHITECTURE.md)**
- **[D2: Reproducible Reference Baseline (FLAML)](docs/D2_REPRODUCIBLE_REFERENCE_BASELINE.md)**
- **[D3: Research Contribution Specification (Multi-Fidelity & Pareto)](docs/D3_RESEARCH_CONTRIBUTION_SPECIFICATION.md)**
- **[D4: Integrated Prototype, Web Dashboard & REST API Guide](docs/D4_INTEGRATED_PROTOTYPE_GUIDE.md)**
- **[D5: Acceptance & Verification Report (AC-1..4 & NT-1..6)](docs/D5_ACCEPTANCE_AND_VERIFICATION_REPORT.md)**
- **[D6: Repository & Reproducibility Package](docs/D6_REPRODUCIBILITY_PACKAGE.md)**
- **[D7: Final Research Report, Viva Defense Script & Demonstration Guide](docs/D7_FINAL_RESEARCH_REPORT_AND_VIVA.md)**

