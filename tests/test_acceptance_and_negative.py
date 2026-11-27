"""Tests for formal Acceptance Criteria (AC-1..4) and Mandatory Negative Tests (NT-1..6)."""

from pathlib import Path
import pytest

from src.experiments.acceptance import (
    run_full_acceptance_suite,
    validate_comparison_fairness,
    verify_ac1_representative_operation,
    verify_ac2_boundary_and_failure_operation,
    verify_ac3_independent_acceptance_evidence,
    verify_ac4_frozen_resource_envelope,
    verify_nt1_research_contribution,
    verify_nt2_interface_state_recovery,
    verify_nt3_overclaiming_generalization,
    verify_nt4_library_independence,
    verify_nt5_unequal_comparison_detection,
    verify_nt6_uncertainty_and_operational_cost,
)


def test_ac1_representative_operation():
    res = verify_ac1_representative_operation()
    assert res["status"] == "PASS"
    assert res["zero_overlap"] is True


def test_ac2_boundary_and_abstention():
    res = verify_ac2_boundary_and_failure_operation()
    assert res["status"] == "PASS"
    assert res["abstention_verified"] is True


def test_ac3_independent_evidence():
    res = verify_ac3_independent_acceptance_evidence()
    assert res["status"] == "PASS"
    assert res["duration_excluded"] is True


def test_ac4_frozen_envelope():
    res = verify_ac4_frozen_resource_envelope()
    assert res["status"] == "PASS"


def test_nt1_research_contribution():
    res = verify_nt1_research_contribution()
    assert res["status"] == "PASS"
    assert res["evaluations_count"] > 0


def test_nt2_interface_state_recovery():
    res = verify_nt2_interface_state_recovery()
    assert res["status"] == "PASS"


def test_nt3_overclaiming_rejection():
    res = verify_nt3_overclaiming_generalization()
    assert res["status"] == "PASS"


def test_nt4_library_independence():
    res = verify_nt4_library_independence()
    assert res["status"] == "PASS"


def test_nt5_unequal_comparison_detection():
    res = verify_nt5_unequal_comparison_detection()
    assert res["status"] == "PASS"


def test_validate_comparison_fairness_positive_and_negative():
    base = {"dataset": "bank.csv", "dataset_version": "v1", "split_ratios": (0.64, 0.16, 0.20), "seed": 42, "budget_seconds": 60.0, "n_jobs": 1, "estimator_list": ["rf", "lrl2"]}
    assert validate_comparison_fairness(base, dict(base))["is_fair"] is True
    unequal = validate_comparison_fairness(base, {**base, "budget_seconds": 120.0, "seed": 7})
    assert unequal["is_fair"] is False
    assert len(unequal["mismatches"]) == 2


def test_nt6_uncertainty_and_cost():
    res = verify_nt6_uncertainty_and_operational_cost()
    assert res["status"] == "PASS"
    assert res["joules_computed"] > 0


def test_full_acceptance_suite_runner(tmp_path):
    out_file = tmp_path / "acceptance_report.json"
    report = run_full_acceptance_suite(output_path=out_file)
    assert report["all_passed"] is True
    assert out_file.exists()
