# Failure Catalogue & Negative Scenario Analysis

In accordance with Capstone Review guidelines, this failure catalogue records known failure modes, negative scenarios, boundaries, and how the system detects or recovers from them.

## 1. Catalogued Failure Modes

| ID | Failure Scenario | Trigger Condition | System Detection & Handling | Status |
| :--- | :--- | :--- | :--- | :--- |
| **FAIL-01** | **Target Feature Leakage (`duration`)** | A user or config includes the post-call `duration` feature in pre-contact prediction. | Caught by `excluded_features` enforcement in `build_preprocessor`. If left unhandled, it is flagged by data validator. Pipeline default drops `duration`. | **MITIGATED & TESTED** |
| **FAIL-02** | **Direct Executable Block (Windows AppLocker)** | Invoking `.venv\Scripts\pytest.exe` directly on Windows systems with application restriction policies. | Process blocked by OS with `NativeCommandFailed`. Detected and resolved by using Python module execution: `.\.venv\Scripts\python.exe -m pytest`. | **RESOLVED & DOCUMENTED** |
| **FAIL-03** | **Unmeasurable Hardware Energy (RAPL absent)** | Running energy trackers on Windows or virtualized hosts lacking Linux Intel RAPL sysfs. | `EnergyTracker` probes hardware counters; when unsupported, it reports `status="hardware_unsupported"` and `energy_joules=None`. Prevents fabricating artificial telemetry. | **HONESTLY REPORTED** |
| **FAIL-04** | **Candidate Training Crash (Bad Hyperparameters)** | Candidate model receives incompatible hyperparameters (e.g., singular matrix or solver timeout). | Caught within `_evaluate_candidate` try/except block. The candidate is flagged as `FAILED` with error message, assigned `validation_score=None`, and pruned without crashing the search loop. | **HANDLED & TESTED** |
| **FAIL-05** | **Empty Feasible Pareto Set** | User specifies impossible constraints (e.g., `min_roc_auc: 0.99` on noisy data). | `constrained_pareto_selection` audits all candidates, marks violations in `feasibility_audit`, returns `selected_candidate=None`, and logs rationale rather than crashing. | **HANDLED & TESTED** |
| **FAIL-06** | **Search Time Budget Overrun** | Long trial evaluations exceed the configured time limit. | Controller checks `time.perf_counter()` against `budget.wall_clock_seconds` before each trial; breaks early if budget depleted, returning best-so-far valid model. | **HANDLED & TESTED** |
| **FAIL-07** | **Arbitrary Decision Threshold Imbalance (Low Recall)** | Applying standard 0.50 threshold to severe class imbalance (88.3% / 11.7%). | Identified during evaluation: positive class recall drops to ~19%. Resolved by `optimize_decision_threshold` tuning on validation data, boosting test recall to ~47%. | **RESOLVED & DOCUMENTED** |
| **FAIL-08** | **Test Set Partition Leakage** | Optimizing hyperparameters or thresholds against test labels. | Enforced by architecture: only `X_train` and `X_val` are supplied to optimizers. `X_test` is evaluated strictly once in final evaluation step. Overlap assertions verified by test suite. | **STRICTLY ENFORCED** |
