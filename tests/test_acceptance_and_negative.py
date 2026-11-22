"""Tests for formal Acceptance Criteria (AC-1..4) and Mandatory Negative Tests (NT-1..6)."""

from pathlib import Path
import pytest

from src.experiments.acceptance import (
    run_full_acceptance_suite,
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


def test_nt6_uncertainty_and_cost():
    res = verify_nt6_uncertainty_and_operational_cost()
    assert res["status"] == "PASS"
    assert res["joules_computed"] > 0


def test_full_acceptance_suite_runner(tmp_path):
    out_file = tmp_path / "acceptance_report.json"
    report = run_full_acceptance_suite(output_path=out_file)
    assert report["all_passed"] is True
    assert out_file.exists()
