# Experiment Protocol: O2 Reference AutoML Baseline

> **Evidence status correction (2026-11-27).** The local deterministic test
> partition described below has been used repeatedly in historical O2/O3 runs.
> The implementation can demonstrate training/validation/test *separation*, but
> those historical results cannot be presented as an untouched independent final
> acceptance set. They are `historical_exploratory` under
> [the evidence manifest](EVIDENCE_MANIFEST.md). A valid independent acceptance
> run requires the locked-partition protocol in section 8.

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
- **Test (20%)**: 9,043 samples (separate from training/search in code). The
  repository's fixed version of this partition has historical repeat use and is
  therefore a reproducible development/evaluation partition, not an untouched
  final acceptance partition.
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
3. **Frozen-evaluation rule for new controlled runs**: Predictions and metrics on
   a locked final partition are generated once after model and hyperparameters
   are finalized. The existing local `X_test` does not meet this rule
   retrospectively because it has been evaluated in prior experiments.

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
- **Wall-Clock Runtime**: Measured with a monotonic high-precision timer and a
  documented boundary from workload start through named completion events.
- **CPU Utilization**: Background sampling of mean and peak CPU percentage across process threads.
- **Memory Consumption**: Peak Resident Set Size (RSS) in megabytes.
- **Energy Tracking**: Direct hardware readings are used only where supported.
  Otherwise the result is explicitly `unavailable` or a labelled
  `estimated_tdp_proxy`; an estimate is never called measured electricity or
  measured carbon.

---

## 5. Comparison and KPI protocol

The O2 reference and O3 contribution must be compared only after freezing the
same dataset identity, partition identity, seed policy, search-space assumptions,
worker limits, software versions, workload budget, and measurement boundary.
All actual overrides (for example effective `n_jobs`) must be written into the
run manifest.

The following evidence rules apply:

- KPI-1, KPI-3, KPI-4 and KPI-6 require linked O2/O3 records, condition slices,
  and uncertainty reporting where sample support permits it.
- KPI-2 requires at least 30 measured trials per condition and reports failures,
  p50, p95 and p99. Fewer trials yield `INCONCLUSIVE`.
- KPI-5 needs comparable per-candidate energy evidence using the same
  measurement boundary and method for both methods. Missing or mixed
  direct/proxy evidence yields `INCONCLUSIVE` or `INVALID`, not PASS.
- All mandatory KPIs and negative tests must be PASS before an overall acceptance
  result can be PASS. A FAIL, INCONCLUSIVE, INVALID, BLOCKED, or NOT IMPLEMENTED
  mandatory item prevents aggregate PASS.

Search regret computed from a method's own search trajectory is a diagnostic; it
is not automatically a cross-method KPI oracle. Any cross-method regret claim
must name the common, frozen reference/oracle.

---

## 6. Historical-results handling

Existing artifacts and database rows are preserved. They must be labelled
`historical_exploratory` unless a record proves all fields required by the
[Evidence Manifest](EVIDENCE_MANIFEST.md), including an unexposed partition and
the frozen resource envelope. Old figures and reports may illustrate prior runs,
but must not be used to assert a university KPI PASS without revalidation.

---

## 7. Failure, degraded operation, and recovery evidence

Each NT-1 through NT-6 execution must retain a fixture/test ID, trigger,
preconditions, version/configuration, expected and observed behaviour, structured
log/measurement references, detection result, safe/degraded response, recovery
procedure and recovery time, and residual risk. A unit test that merely exercises
a helper is not by itself evidence that the integrated failure/recovery path
worked.

---

## 8. Locked independent acceptance protocol

1. Obtain an assessor-controlled locked final partition or newly sourced external
   validation data after search/model choices are frozen. If this is unavailable,
   mark independent-evidence dependent acceptance items `INCONCLUSIVE`.
2. Create a pre-run manifest containing the dataset SHA-256, canonical partition
   fingerprint, code revision, configs, resource envelope, intended number of
   trials, and measurement boundary.
3. Execute O2 and O3 under that identical envelope; retain failures rather than
   dropping them from timing/resource summaries.
4. Link raw experiment/candidate observations to machine-readable KPI and
   negative-test reports. Include condition-wise metrics and uncertainty where
   supported.
5. Preserve the signed or content-addressed manifest and publish a source-to-
   claim index. This is the first point at which an `independent_acceptance`
   evidence class can be assigned.
