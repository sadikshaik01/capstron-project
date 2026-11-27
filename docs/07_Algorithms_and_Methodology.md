# 07. Algorithms and Methodology

## Candidate Estimators (`src/optimization/space.py`)
Our search space samples reproducible configurations (`CandidateConfig`) across four scikit-learn classifier families:
1. **Random Forest (`rf` / `RandomForestClassifier`):** Ensemble of decision trees trained on bootstrap samples. Strong on tabular data with non-linear interactions; won both O2 (`0.79878`–`0.80601`) and O3 (`0.79746`).
2. **Extra Trees (`extra_tree` / `ExtraTreesClassifier`):** Similar to Random Forest, but splits thresholds randomly—faster training, slightly higher variance.
3. **Logistic Regression L1 (`lrl1`):** Linear classifier with L1 (Lasso) penalty using `saga` solver (`max_iter=400`). Produces sparse weights, though unscaled numeric features cause slower convergence (`~0.40` AUC without scaling).
4. **Logistic Regression L2 (`lrl2`):** Linear classifier with L2 (Ridge) penalty using `lbfgs` solver (`~0.76` AUC). Very fast baseline linear model.

*(Optional `lgbm` and `xgb` wrappers exist in `space.py`, raising an explicit error if those optional packages are not installed.)*

## Reference Baseline (`O2` — `src/experiments/baseline.py`)
Uses **Microsoft FLAML** (`flaml.AutoML`) with `eval_method="holdout"`, `X_val`/`y_val`, `metric="roc_auc"`, `n_jobs=1`, `seed=42` over the same `[lrl1, lrl2, rf, extra_tree]` estimator list.
