# Reproducibility Protocol & Environment Provenance

## 1. Hardware & Platform Provenance

All recorded benchmarks and tests were executed on the following documented host platform:
- **Operating System:** Windows 11 Enterprise / Pro (64-bit, Build 26200)
- **Processor:** Intel Core 64-bit Processor (12 logical cores, 10 physical cores)
- **Primary Memory (RAM):** 16.0 GB physical memory
- **Python Runtime:** Python 3.12.14 (CPython, 64-bit AMD64)

---

## 2. Software Dependencies & Exact Pinned Versions

All libraries are installed in `.venv` and verified in run manifests:

| Package | Pinned / Installed Version | Role in Pipeline |
| :--- | :--- | :--- |
| `FLAML` | `2.7.0` | Reference AutoML search engine (`flaml.automl.AutoML`) |
| `scikit-learn` | `1.7.2` | Base estimators, ColumnTransformer, metrics, permutation importance |
| `pandas` | `2.3.3` | Tabular dataframes and CSV persistence |
| `numpy` | `2.5.3` | Numeric arrays, probability operations, random seeds |
| `matplotlib` | `3.11.2` | Diagnostic plotting (`Agg` backend) |
| `psutil` | `7.2.2` | Background process telemetry (CPU %, RAM RSS) |
| `pytest` | `8.4.2` | Automated unit and integration test framework |
| `PyYAML` | `6.0.3` | Configuration loading and validation |
| `joblib` | `1.6.0` | High-efficiency model serialization |
| `python-pptx` | `1.0.2` | Automated slide deck compilation |
| `lightgbm` | `4.7.0` | Gradient boosting candidate estimator family |
| `xgboost` | `2.1.4` | Extreme gradient boosting candidate estimator family |

---

## 3. Seed Policy & Determinism

1. **Partitioning Seed**: Fixed at `seed=42`. Generates identical 64/16/20 train/validation/test row splits.
2. **AutoML Search Seed**: Fixed at `seed=42`. Passed directly to FLAML and Successive Halving candidate sampling.
3. **Subsampling Seed**: Subsample indices for fidelity rungs $r$ are derived deterministically from `seed + rung_idx * 100`.
4. **Permutation Importance Seed**: Set to `random_state=42` with 5 repeated permutations.
5. **No Test Leakage Guarantee**: Preprocessing transformations are fit solely on the training split. Validation probabilities are used for model selection and threshold tuning. The test split is evaluated strictly once.
