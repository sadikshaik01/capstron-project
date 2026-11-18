# Automated Testing & Verification Report

**Project:** *A Budget-Aware Automated Machine Learning Framework with Multi-Fidelity Optimization and Explainable Model Selection* (KLCAP-2026-00160)  
**Review:** In-Term Review 3 (October 2026)  
**Execution Command:** `.\.venv\Scripts\python.exe -m pytest -v`  
**Total Tests:** 102 automated unit, integration, boundary, CLI, and negative tests across 11 test modules  
**Pass Rate:** **100% (102 passed in 22.17 seconds)**  

---

## 1. Test Suite Summary Table

| Test Suite File | Test Objective / Target Component | Test Count | Result |
| :--- | :--- | :---: | :---: |
| [`tests/test_data.py`](file:///c:/bank+marketing/tests/test_data.py) | Semicolon parsing, schema validation, domain checks, missing data handling | 6 | **6 PASSED** |
| [`tests/test_split.py`](file:///c:/bank+marketing/tests/test_split.py) | Deterministic 64/16/20 split, target exclusion, zero index overlap | 3 | **3 PASSED** |
| [`tests/test_preprocessing.py`](file:///c:/bank+marketing/tests/test_preprocessing.py) | ColumnTransformer, median imputation, `duration` exclusion, OHE | 3 | **3 PASSED** |
| [`tests/test_config.py`](file:///c:/bank+marketing/tests/test_config.py) | YAML validation, split ratios, CLI overrides, optimization configs | 12 | **12 PASSED** |
| [`tests/test_telemetry.py`](file:///c:/bank+marketing/tests/test_telemetry.py) | CPU/RAM background sampling, honest unsupported hardware energy abstraction | 2 | **2 PASSED** |
| [`tests/test_metrics.py`](file:///c:/bank+marketing/tests/test_metrics.py) | Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, ECE, Regret, Stability | 5 | **5 PASSED** |
| [`tests/test_multifidelity.py`](file:///c:/bank+marketing/tests/test_multifidelity.py) | Candidate sampling, Successive Halving rungs, Early Stopping, Pareto dominance, constraints, threshold tuning, end-to-end multi-fidelity | 9 | **9 PASSED** |
| [`tests/test_artifacts.py`](file:///c:/bank+marketing/tests/test_artifacts.py) | JSON serialization, Joblib model saving, all diagnostic plots & comparison dashboards | 12 | **12 PASSED** |
| [`tests/test_baseline.py`](file:///c:/bank+marketing/tests/test_baseline.py) | End-to-end integration test of O2 FLAML reference baseline pipeline | 1 | **1 PASSED** |
| [`tests/test_predict_customer.py`](file:///c:/bank+marketing/tests/test_predict_customer.py) | Customer schema validation, latency, threshold decisions, batch CSV inference, business-impact calculator, CLI flags | 44 | **44 PASSED** |
| [`tests/test_failures_and_boundaries.py`](file:///c:/bank+marketing/tests/test_failures_and_boundaries.py) | Negative budget/fidelity rejection, candidate crash resilience, infeasible constraints degraded mode, unequal budget comparison detection, honest recording without inflation | 5 | **5 PASSED** |
| **TOTAL** | **Full Project Verification Suite** | **102** | **102 PASSED (100%)** |

---

## 2. Test Execution Details

```
============================= test session starts =============================
platform win32 -- Python 3.12.14, pytest-8.4.2, pluggy-1.6.0 -- C:\bank+marketing\.venv\Scripts\python.exe
cachedir: .cache\pytest
rootdir: C:\bank+marketing
configfile: pytest.ini
testpaths: tests
collected 102 items

tests/test_artifacts.py::test_artifact_paths_and_json_writing PASSED     [  0%]
tests/test_artifacts.py::test_save_model_and_predictions PASSED          [  1%]
tests/test_artifacts.py::test_create_baseline_plots PASSED               [  2%]
tests/test_artifacts.py::test_budget_comparison_plot PASSED              [  3%]
tests/test_artifacts.py::test_create_test_performance_plot PASSED        [  4%]
tests/test_artifacts.py::test_create_confusion_matrix_plot PASSED        [  5%]
tests/test_artifacts.py::test_create_roc_curve_plot PASSED               [  6%]
tests/test_artifacts.py::test_create_calibration_plot PASSED             [  7%]
tests/test_artifacts.py::test_create_feature_importance_plot PASSED      [  8%]
tests/test_artifacts.py::test_create_pareto_frontier_plot PASSED         [  9%]
tests/test_artifacts.py::test_create_multifidelity_plots_suite PASSED    [ 10%]
tests/test_artifacts.py::test_generate_comparison_dashboard PASSED       [ 11%]
tests/test_baseline.py::test_run_baseline_experiment_end_to_end PASSED   [ 12%]
tests/test_config.py::test_load_and_validate_baseline_yaml PASSED        [ 13%]
tests/test_config.py::test_validate_config_rejects_invalid_split_sum PASSED [ 14%]
tests/test_config.py::test_validate_config_rejects_non_positive_budget PASSED [ 15%]
tests/test_config.py::test_create_experiment_id_and_software_metadata PASSED [ 16%]
tests/test_config.py::test_load_and_validate_multifidelity_yaml PASSED   [ 17%]
tests/test_config.py::test_validate_config_rejects_missing_optimization_sections PASSED [ 18%]
tests/test_config.py::test_validate_config_rejects_invalid_growth_factor PASSED [ 19%]
tests/test_config.py::test_validate_config_rejects_invalid_fidelity_range PASSED [ 20%]
tests/test_config.py::test_validate_config_rejects_invalid_candidate_count PASSED [ 21%]
tests/test_config.py::test_validate_config_rejects_invalid_selection_strategy PASSED [ 22%]
tests/test_config.py::test_validate_config_rejects_invalid_constraint_threshold PASSED [ 23%]
tests/test_config.py::test_multifidelity_cli_defaults_and_overrides PASSED [ 24%]
tests/test_data.py::test_load_dataset_reads_semicolon_csv_and_preserves_literal_unknown PASSED [ 25%]
tests/test_data.py::test_load_dataset_rejects_missing_file_and_missing_target PASSED [ 26%]
tests/test_data.py::test_generic_validation_reports_characteristics_and_nonfatal_findings PASSED [ 27%]
tests/test_data.py::test_validation_detects_target_and_domain_errors PASSED [ 28%]
tests/test_data.py::test_bank_marketing_validator_uses_schema_not_exact_download_size PASSED [ 29%]
tests/test_data.py::test_strict_schema_marks_unexpected_columns_as_errors PASSED [ 30%]
tests/test_failures_and_boundaries.py::test_reject_operation_outside_validated_conditions PASSED [ 31%]
tests/test_failures_and_boundaries.py::test_injected_candidate_failure_does_not_crash_search PASSED [ 32%]
tests/test_failures_and_boundaries.py::test_degraded_mode_when_constraints_violate_all_candidates PASSED [ 33%]
tests/test_failures_and_boundaries.py::test_unequal_budget_comparison_detection PASSED [ 34%]
tests/test_failures_and_boundaries.py::test_negative_result_is_recorded_honestly_without_inflation PASSED [ 35%]
tests/test_metrics.py::test_classification_metrics_standard_binary PASSED [ 36%]
tests/test_metrics.py::test_classification_metrics_rejects_empty_or_mismatched PASSED [ 37%]
tests/test_metrics.py::test_expected_calibration_error_calculation PASSED [ 38%]
tests/test_metrics.py::test_search_regret_and_time_to_target PASSED      [ 39%]
tests/test_metrics.py::test_selection_stability PASSED                   [ 40%]
tests/test_multifidelity.py::test_candidate_sampling_is_deterministic_and_valid PASSED [ 41%]
tests/test_multifidelity.py::test_successive_halving_progression_and_early_stopping PASSED [ 42%]
tests/test_multifidelity.py::test_pareto_dominance_and_frontier_extraction PASSED [ 43%]
tests/test_multifidelity.py::test_constrained_selection_and_rejection_auditing PASSED [ 44%]
tests/test_multifidelity.py::test_empty_feasible_set_handling PASSED     [ 45%]
tests/test_multifidelity.py::test_energy_carbon_proxy_estimation PASSED  [ 46%]
tests/test_multifidelity.py::test_threshold_optimization_improves_recall PASSED [ 47%]
tests/test_multifidelity.py::test_run_multifidelity_experiment_integration PASSED [ 48%]
tests/test_multifidelity.py::test_run_multifidelity_experiment_with_dedicated_config_and_plots PASSED [ 49%]
tests/test_predict_customer.py::TestValidateCustomer::test_valid_record_has_no_errors PASSED [ 50%]
tests/test_predict_customer.py::TestValidateCustomer::test_missing_single_field PASSED [ 50%]
tests/test_predict_customer.py::TestValidateCustomer::test_missing_multiple_fields PASSED [ 51%]
tests/test_predict_customer.py::TestValidateCustomer::test_non_numeric_age PASSED [ 52%]
tests/test_predict_customer.py::TestValidateCustomer::test_out_of_range_age_low PASSED [ 53%]
tests/test_predict_customer.py::TestValidateCustomer::test_out_of_range_age_high PASSED [ 54%]
tests/test_predict_customer.py::TestValidateCustomer::test_invalid_job PASSED [ 55%]
tests/test_predict_customer.py::TestValidateCustomer::test_invalid_month PASSED [ 56%]
tests/test_predict_customer.py::TestValidateCustomer::test_invalid_contact PASSED [ 57%]
tests/test_predict_customer.py::TestValidateCustomer::test_pdays_minus_one_is_valid PASSED [ 58%]
tests/test_predict_customer.py::TestValidateCustomer::test_negative_campaign_is_rejected PASSED [ 59%]
tests/test_predict_customer.py::TestPredict::test_returns_probability_in_unit_interval PASSED [ 60%]
tests/test_predict_customer.py::TestPredict::test_latency_is_positive PASSED [ 61%]
tests/test_predict_customer.py::TestPredict::test_decision_default_threshold_below_50 PASSED [ 62%]
tests/test_predict_customer.py::TestPredict::test_decision_default_threshold_above_50 PASSED [ 63%]
tests/test_predict_customer.py::TestPredict::test_decision_optimal_threshold_above PASSED [ 64%]
tests/test_predict_customer.py::TestPredict::test_decision_optimal_threshold_below PASSED [ 65%]
tests/test_predict_customer.py::TestPredict::test_optimal_threshold_absent PASSED [ 66%]
tests/test_predict_customer.py::TestLoadBundle::test_load_real_bundle PASSED [ 67%]
tests/test_predict_customer.py::TestLoadBundle::test_missing_file_raises_file_not_found PASSED [ 68%]
tests/test_predict_customer.py::TestLoadBundle::test_bundle_missing_required_key_raises_key_error PASSED [ 69%]
tests/test_predict_customer.py::TestPredictBatch::test_output_columns_are_present PASSED [ 70%]
tests/test_predict_customer.py::TestPredictBatch::test_probability_values_in_unit_interval PASSED [ 71%]
tests/test_predict_customer.py::TestPredictBatch::test_source_csv_is_not_modified PASSED [ 72%]
tests/test_predict_customer.py::TestPredictBatch::test_output_preserves_original_columns PASSED [ 73%]
tests/test_predict_customer.py::TestPredictBatch::test_same_path_raises_value_error PASSED [ 74%]
tests/test_predict_customer.py::TestPredictBatch::test_missing_column_raises_value_error PASSED [ 75%]
tests/test_predict_customer.py::TestPredictBatch::test_nonexistent_input_raises_file_not_found PASSED [ 76%]
tests/test_predict_customer.py::TestPredictBatch::test_threshold_classifications_match_probability PASSED [ 77%]
tests/test_predict_customer.py::TestPredictBatch::test_no_optimal_threshold_in_bundle PASSED [ 78%]
tests/test_predict_customer.py::TestBusinessImpactReport::test_returns_non_empty_string PASSED [ 79%]
tests/test_predict_customer.py::TestBusinessImpactReport::test_contains_assumption_labels PASSED [ 80%]
tests/test_predict_customer.py::TestBusinessImpactReport::test_no_actual_savings_claimed PASSED [ 81%]
tests/test_predict_customer.py::TestBusinessImpactReport::test_with_precision_and_recall PASSED [ 82%]
tests/test_predict_customer.py::TestBusinessImpactReport::test_without_precision_recall_shows_warning PASSED [ 83%]
tests/test_predict_customer.py::TestBusinessImpactReport::test_campaign_size_reflected_in_output PASSED [ 84%]
tests/test_predict_customer.py::test_sample_profile_produces_valid_probability PASSED [ 85%]
tests/test_predict_customer.py::test_sample_profile_below_default_threshold PASSED [ 86%]
tests/test_predict_customer.py::test_batch_with_real_bundle PASSED       [ 87%]
tests/test_predict_customer.py::TestCLIMain::test_sample_flag_exits_zero PASSED [ 88%]
tests/test_predict_customer.py::TestCLIMain::test_missing_model_exits_one PASSED [ 89%]
tests/test_predict_customer.py::TestCLIMain::test_batch_without_output_exits_one PASSED [ 90%]
tests/test_predict_customer.py::TestCLIMain::test_business_impact_alone_exits_zero PASSED [ 91%]
tests/test_predict_customer.py::TestCLIMain::test_individual_flags_valid_exits_zero PASSED [ 92%]
tests/test_preprocessing.py::test_default_pipeline_excludes_duration_and_transforms_unseen_categories PASSED [ 93%]
tests/test_preprocessing.py::test_imputation_statistics_are_fit_on_training_partition_only PASSED [ 94%]
tests/test_preprocessing.py::test_build_preprocessor_automatically_omits_target_and_custom_exclusions PASSED [ 95%]
tests/test_split.py::test_split_has_requested_ratios_stratification_and_no_overlap PASSED [ 96%]
tests/test_split.py::test_split_is_deterministic_and_removes_target_from_every_feature_matrix PASSED [ 97%]
tests/test_split.py::test_split_rejects_invalid_or_unauditable_input PASSED [ 98%]
tests/test_telemetry.py::test_telemetry_tracker_samples_and_aggregates PASSED [ 99%]
tests/test_telemetry.py::test_energy_abstraction_honest_unsupported PASSED [100%]

============================ 102 passed in 22.17s =============================
```
