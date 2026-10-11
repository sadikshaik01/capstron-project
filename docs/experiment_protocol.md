# Experiment Protocol: O2 Reference AutoML Baseline

## 1. Experimental Goals & Scope (Review-2 / CP1)
This experiment establishes the **O2 Reference AutoML Baseline** for the Capstone project *"A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection"*.

The primary objectives at this stage are:
1. **O1**: Data validation, leakage prevention, and leakage-resistant 64/16/20 partitioning.
2. **O2**: Reproducible reference AutoML baseline with FLAML under constrained computational budgets.

---

## 2. Experimental Setup

### Dataset Partitioning
- **Total Samples**: 45,211
- **Train (64%)**: 28,934 samples (used exclusively for model training and fitting preprocessors).
- **Validation (16%)**: 7,234 samples (used exclusively during AutoML search for trial evaluation and model selection).
- **Test (20%)**: 9,043 samples (strictly isolated; evaluated only once after model search is complete).
- **Stratification**: Enabled on all partitions to preserve the 88.3% / 11.7% class balance.

### Search Space & AutoML Configuration
- **AutoML Engine**: FLAML (Fast and Lightweight AutoML).
- **Search Strategy**: Cost-frugal BlendSearch / CFO.
- **Model Family Candidates**: Logistic Regression (L1 & L2 penalties), Random Forest, Extra Trees, LightGBM, XGBoost.
- **Target Objective**: Maximize Validation ROC-AUC (minimize holdout validation loss).
- **Budgets Evaluated**: 60 seconds, 120 seconds, 300 seconds.

---

## 3. Strict Partition Isolation Rules
To guarantee scientific validity and prevent test leakage:
1. **Zero Preprocessing Leakage**: Missing value imputers and One-Hot encoders are fit solely on `X_train`.
2. **Zero Search Leakage**: FLAML evaluates candidate trials against `X_val`, `y_val`. The test set `X_test`, `y_test` is never passed to `AutoML.fit()`.
3. **Single Test Evaluation**: Predictions and metrics on `X_test` are generated exactly once after the best model and hyperparameters are finalized.

---

## 4. Evaluation Metrics

### Classification Performance
- **Accuracy**: Overall classification correctness.
- **Precision**: Positive predictive value for deposit subscriptions (`y = "yes"`).
- **Recall**: Sensitivity / true positive rate for deposit subscriptions.
- **F1-Score**: Harmonic mean of precision and recall.
- **ROC-AUC**: Area under the receiver operating characteristic curve (evaluated across predicted probabilities).
- **Confusion Matrix**: Full 2x2 contingency matrix on the held-out test partition.

### Calibration Quality
- **Expected Calibration Error (ECE)**: 10 uniform-width probability bins measuring the discrepancy between predicted confidence and empirical frequency.

### Search Efficiency & Regret
- **Search Regret**: Best-so-far performance gap across search trials.
- **Quality Under Budget (QUB)**: Maximum validation score achieved within given time boundaries.
- **Time to Target (TTT)**: Wall-clock time required to hit specified performance thresholds.
- **Selection Stability**: Pairwise model selection consistency across repeated runs with different random seeds.

### Resource Telemetry
- **Wall-Clock Runtime**: Measured with high-precision system timers.
- **CPU Utilization**: Background sampling of mean and peak CPU percentage across process threads.
- **Memory Consumption**: Peak Resident Set Size (RSS) in megabytes.
- **Energy Tracking**: Hardware energy abstraction; marked as `hardware_unsupported` on platforms lacking direct sensor interfaces (never fabricated).
