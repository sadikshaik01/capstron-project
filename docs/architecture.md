# System Architecture: Budget-Aware AutoML Framework with Multi-Fidelity Optimization

> **Evidence correction:** The deterministic split shown below is valid for
> engineering tests, but its historical test partition has been reused. New
> manifests now carry split fingerprints and classify ordinary runs as
> exploratory. Only externally locked acceptance partitions may support an
> independent acceptance claim.

## 1. Architectural Overview
The framework implements an end-to-end Automated Machine Learning pipeline specifically designed for resource-constrained tabular classification on imbalanced bank marketing data.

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
|   - Excludes leakage feature 'duration' by default                                |
|   - Numeric: SimpleImputer(strategy='median')                                     |
|   - Categorical: SimpleImputer('__missing__') + OneHotEncoder(ignore_unknown)     |
|   * Preprocessor fits STRICTLY on 64% Train partition; Val and Test transformed   |
+---------------------------------------------|-------------------------------------+
                                              v
+-----------------------------------------------------------------------------------+
|                       OPTIMIZATION SUBSYSTEMS (Review 3)                          |
|                                                                                   |
|   [Subsystem A: Reference Baseline]      [Subsystem B: Proposed Contribution]     |
|   - FLAML BlendSearch / CFO              - Successive Halving Multi-Fidelity     |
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

## 2. Key Modules and Responsibilities

1. **`src/data/`**:
   - `loader.py`: Semicolon-delimited parsing, value-preserving raw loader.
   - `validator.py`: Pure-inspection schema, categorical domain, and missing-value checks.
   - `splitter.py`: Stratified two-stage 64/16/20 train/validation/test splitter with partition non-overlap assertions.
   - `preprocessing.py`: Leakage-preventing `ColumnTransformer` pipeline. Excludes `duration`. Fits solely on training data.

2. **`src/optimization/`**:
   - `interfaces.py`: Abstract protocols (`SearchController`, `SearchBudget`, `CandidateEvaluation`, `SearchResult`).
   - `space.py`: Reproducible candidate hyperparameter sampling across estimator families.
   - `successive_halving.py`: Successive Halving controller with progressive fidelity, early stopping, and time budget control.
   - `pareto.py`: Multi-objective Pareto dominance, constraint filtering, knee-point selection, and transparent energy/carbon proxy modeling.

3. **`src/experiments/`**:
   - `baseline.py`: Reproducible FLAML reference AutoML baseline runner.
   - `multifidelity_experiment.py`: End-to-end multi-fidelity pipeline runner.
   - `explainability.py`: Permutation feature importance, selection explanations, and decision threshold optimization.
   - `telemetry.py`: Process-level CPU %, RAM RSS, and honest hardware energy abstraction.
   - `artifacts.py`: Atomic artifact persistence and diagnostic plotting.

4. **`src/metrics/`**:
   - `classification.py`: Standard binary classification metrics including ROC-AUC and PR-AUC.
   - `calibration.py`: Fixed-width 10-bin Expected Calibration Error (ECE) and reliability diagnostics.
   - `regret.py`: Cumulative best-so-far search regret, Quality Under Budget (QUB), and Time to Target (TTT).
   - `stability.py`: Pairwise model selection consistency across random seeds.
