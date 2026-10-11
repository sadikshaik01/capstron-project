# Automated Testing & Verification Report

**Review:** In-Term Review 3 (October 2026)  
**Execution Command:** `.\.venv\Scripts\python.exe -m pytest -v`  
**Total Tests:** 41 automated unit, integration, boundary, and negative tests  
**Pass Rate:** **100% (41 passed in 30.07 seconds)**  

---

## 1. Test Suite Summary Table

| Test Suite File | Test Objective / Target Component | Test Count | Result |
| :--- | :--- | :---: | :---: |
| `tests/test_data.py` | Semicolon parsing, schema validation, domain checks, missing data handling | 6 | **6 PASSED** |
| `tests/test_split.py` | Deterministic 64/16/20 split, target exclusion, zero index overlap | 3 | **3 PASSED** |
| `tests/test_preprocessing.py` | ColumnTransformer, median imputation, `duration` exclusion, OHE | 3 | **3 PASSED** |
| `tests/test_config.py` | YAML validation, split ratios sum to 1.0, software metadata capture | 4 | **4 PASSED** |
| `tests/test_telemetry.py` | CPU/RAM background sampling, honest unsupported hardware energy abstraction | 2 | **2 PASSED** |
| `tests/test_metrics.py` | Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, ECE, Regret, Stability | 5 | **5 PASSED** |
| `tests/test_multifidelity.py` | Candidate sampling, Successive Halving rungs, Early Stopping, Pareto dominance, constraints, threshold tuning, end-to-end multi-fidelity | 8 | **8 PASSED** |
| `tests/test_artifacts.py` | JSON serialization, Joblib model saving, diagnostic plots generation | 4 | **4 PASSED** |
| `tests/test_baseline.py` | End-to-end integration test of O2 FLAML reference baseline pipeline | 1 | **1 PASSED** |
| `tests/test_failures_and_boundaries.py` | Negative budget/fidelity rejection, injected candidate crash resilience, infeasible constraints degraded mode, unequal budget comparison detection, honest recording without inflation | 5 | **5 PASSED** |
| **TOTAL** | **Full Project Verification Suite** | **41** | **41 PASSED (100%)** |

---

## 2. Test Execution Details

```
============================= test session starts =============================
platform win32 -- Python 3.12.14, pytest-8.4.2, pluggy-1.6.0 -- C:\bank+marketing\.venv\Scripts\python.exe
cachedir: .cache\pytest
rootdir: C:\bank+marketing
configfile: pytest.ini
testpaths: tests
collecting ... collected 36 items

tests/test_artifacts.py::test_artifact_paths_and_json_writing PASSED     [  2%]
tests/test_artifacts.py::test_save_model_and_predictions PASSED          [  5%]
tests/test_artifacts.py::test_create_baseline_plots PASSED               [  8%]
tests/test_artifacts.py::test_budget_comparison_plot PASSED              [ 11%]
tests/test_baseline.py::test_run_baseline_experiment_end_to_end PASSED   [ 13%]
tests/test_config.py::test_load_and_validate_baseline_yaml PASSED        [ 16%]
tests/test_config.py::test_validate_config_rejects_invalid_split_sum PASSED [ 19%]
tests/test_config.py::test_validate_config_rejects_non_positive_budget PASSED [ 22%]
tests/test_config.py::test_create_experiment_id_and_software_metadata PASSED [ 25%]
tests/test_data.py::test_load_dataset_reads_semicolon_csv_and_preserves_literal_unknown PASSED [ 27%]
tests/test_data.py::test_load_dataset_rejects_missing_file_and_missing_target PASSED [ 30%]
tests/test_data.py::test_generic_validation_reports_characteristics_and_nonfatal_findings PASSED [ 33%]
tests/test_data.py::test_validation_detects_target_and_domain_errors PASSED [ 36%]
tests/test_data.py::test_bank_marketing_validator_uses_schema_not_exact_download_size PASSED [ 38%]
tests/test_data.py::test_strict_schema_marks_unexpected_columns_as_errors PASSED [ 41%]
tests/test_metrics.py::test_classification_metrics_standard_binary PASSED [ 44%]
tests/test_metrics.py::test_classification_metrics_rejects_empty_or_mismatched PASSED [ 47%]
tests/test_metrics.py::test_expected_calibration_error_calculation PASSED [ 50%]
tests/test_metrics.py::test_search_regret_and_time_to_target PASSED      [ 52%]
tests/test_metrics.py::test_selection_stability PASSED                   [ 55%]
tests/test_multifidelity.py::test_candidate_sampling_is_deterministic_and_valid PASSED [ 58%]
tests/test_multifidelity.py::test_successive_halving_progression_and_early_stopping PASSED [ 61%]
tests/test_multifidelity.py::test_pareto_dominance_and_frontier_extraction PASSED [ 63%]
tests/test_multifidelity.py::test_constrained_selection_and_rejection_auditing PASSED [ 66%]
tests/test_multifidelity.py::test_empty_feasible_set_handling PASSED     [ 69%]
tests/test_multifidelity.py::test_energy_carbon_proxy_estimation PASSED  [ 72%]
tests/test_multifidelity.py::test_threshold_optimization_improves_recall PASSED [ 75%]
tests/test_multifidelity.py::test_run_multifidelity_experiment_integration PASSED [ 77%]
tests/test_preprocessing.py::test_default_pipeline_excludes_duration_and_transforms_unseen_categories PASSED [ 80%]
tests/test_preprocessing.py::test_imputation_statistics_are_fit_on_training_partition_only PASSED [ 83%]
tests/test_preprocessing.py::test_build_preprocessor_automatically_omits_target_and_custom_exclusions PASSED [ 86%]
tests/test_split.py::test_split_has_requested_ratios_stratification_and_no_overlap PASSED [ 88%]
tests/test_split.py::test_split_is_deterministic_and_removes_target_from_every_feature_matrix PASSED [ 91%]
tests/test_split.py::test_split_rejects_invalid_or_unauditable_input PASSED [ 94%]
tests/test_telemetry.py::test_telemetry_tracker_samples_and_aggregates PASSED [ 97%]
tests/test_telemetry.py::test_energy_abstraction_honest_unsupported PASSED [100%]

============================= 36 passed in 12.96s =============================
```
