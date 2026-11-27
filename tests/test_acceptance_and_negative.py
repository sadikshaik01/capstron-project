"""Tests for evidence-gated acceptance and mandatory negative-test safeguards.

These tests deliberately distinguish a passing *fixture* from the repository's
historical experiment evidence.  A fixture proves the calculator works; it
does not make historical results independent acceptance evidence.
"""

from __future__ import annotations

import json
from pathlib import Path

from src.experiments.acceptance import (
    calculate_kpis,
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


def _write_pair_fixture(
    root: Path,
    *,
    pairs: int = 30,
    evidence_classification: str = "independent_acceptance",
    evaluation_mode: str = "acceptance",
    o3_auc: float = 0.85,
) -> None:
    """Build compact, pre-declared O2/O3 records for acceptance-engine tests."""
    metrics_dir = root / "metrics"
    metrics_dir.mkdir(parents=True)
    records = []
    for index in range(pairs):
        for algorithm in ("o2", "o3"):
            exp_id = f"{algorithm}_fixture_{index:02d}"
            config = {
                "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": index},
                "baseline": {"time_budget_seconds": 60.0, "n_jobs": 1, "estimator_list": ["rf", "lrl2"]},
                "multifidelity": {"time_budget_seconds": 60.0, "n_jobs": 1, "estimator_list": ["rf", "lrl2"]},
            }
            manifest = {
                "configuration": config,
                "dataset": {"name": "fixture-bank", "sha256": "fixture-dataset-v1"},
                "split_manifest": {"split_manifest_sha256": f"fixture-split-{index:02d}"},
                "evidence": {
                    "evaluation_mode": evaluation_mode,
                    "classification": evidence_classification,
                    "split_manifest_sha256": f"fixture-split-{index:02d}",
                },
                "resource_boundary": {"name": "search_fit_only_v1", "hardware_fingerprint": "fixture-host"},
            }
            metric = {
                "energy_accounting": {
                    "method": "tdp_cpu_proxy_model",
                    "status": "proxy_estimated",
                    "per_candidate_joules": 10.0 if algorithm == "o2" else 7.0,
                },
                "cross_method_regret": {
                    "value": 0.10 if algorithm == "o2" else 0.07,
                    "critical_condition_worse": False,
                },
            }
            (metrics_dir / f"{exp_id}_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            (metrics_dir / f"{exp_id}.json").write_text(json.dumps(metric), encoding="utf-8")
            records.append({
                "experiment_id": exp_id,
                "task": "binary_classification" if algorithm == "o2" else "multifidelity_pareto_optimization",
                "dataset": "fixture-bank",
                "seed": index,
                "budget": 60.0,
                "runtime": 100.0 if algorithm == "o2" else 70.0,
                "test_roc_auc": 0.80 if algorithm == "o2" else o3_auc,
                "calibration_error": 0.03 if algorithm == "o2" else 0.02,
                "model": "rf",
            })
    (root / "experiments_summary.json").write_text(json.dumps(records), encoding="utf-8")


def test_component_ac1_representative_operation() -> None:
    result = verify_ac1_representative_operation()
    assert result["status"] == "PASS"
    assert result["zero_overlap"] is True
    assert result["duration_excluded"] is True


def test_component_ac2_boundary_and_abstention() -> None:
    result = verify_ac2_boundary_and_failure_operation()
    assert result["status"] == "PASS"
    assert result["abstention_verified"] is True


def test_historical_repository_evidence_is_not_independent_acceptance() -> None:
    assert verify_ac3_independent_acceptance_evidence()["status"] == "INVALID"
    assert verify_ac4_frozen_resource_envelope()["status"] in {"INVALID", "INCONCLUSIVE"}


def test_kpi_calculator_can_pass_only_with_complete_independent_fixture(tmp_path: Path) -> None:
    results_root = tmp_path / "results"
    results_root.mkdir()
    _write_pair_fixture(results_root)

    kpis = calculate_kpis(results_root)
    assert {result["status"] for result in kpis.values()} == {"PASS"}
    assert kpis["KPI-2_Time_To_Target"]["achieved"]["p95_ratio"] == 0.7
    assert kpis["KPI-5_Energy_Per_Candidate"]["achieved"] == [7.0] * 30

    report = run_full_acceptance_suite(
        output_path=tmp_path / "acceptance_report.json", results_root=results_root
    )
    assert report["all_passed"] is True
    assert report["overall_status"] == "PASS"


def test_kpi_quality_failure_is_calculated_not_hard_coded(tmp_path: Path) -> None:
    results_root = tmp_path / "results"
    results_root.mkdir()
    _write_pair_fixture(results_root, o3_auc=0.79)
    kpis = calculate_kpis(results_root)
    assert kpis["KPI-1_Quality_Under_Budget"]["status"] == "FAIL"


def test_kpi_insufficient_trials_is_inconclusive(tmp_path: Path) -> None:
    results_root = tmp_path / "results"
    results_root.mkdir()
    _write_pair_fixture(results_root, pairs=1)
    kpis = calculate_kpis(results_root)
    assert kpis["KPI-2_Time_To_Target"]["status"] == "INCONCLUSIVE"
    assert kpis["KPI-6_Selection_Stability"]["status"] == "INCONCLUSIVE"


def test_historical_or_unlocked_evidence_is_invalid(tmp_path: Path) -> None:
    results_root = tmp_path / "results"
    results_root.mkdir()
    _write_pair_fixture(
        results_root,
        evidence_classification="historical_exploratory",
        evaluation_mode="exploratory",
    )
    kpis = calculate_kpis(results_root)
    assert kpis["KPI-1_Quality_Under_Budget"]["status"] == "INVALID"
    assert kpis["KPI-5_Energy_Per_Candidate"]["status"] == "INVALID"


def test_negative_test_guards_are_truthful_for_current_historical_evidence() -> None:
    assert verify_nt1_research_contribution()["status"] == "PASS"
    assert verify_nt2_interface_state_recovery()["status"] == "PASS"
    assert verify_nt3_overclaiming_generalization()["status"] == "PASS"
    assert verify_nt4_library_independence()["status"] == "PASS"
    assert verify_nt5_unequal_comparison_detection()["status"] == "PASS"
    assert verify_nt6_uncertainty_and_operational_cost()["status"] == "PASS"


def test_validate_comparison_fairness_positive_and_negative() -> None:
    base = {
        "dataset": "bank.csv", "dataset_version": "v1", "split_manifest_sha256": "split-v1",
        "split_ratios": (0.64, 0.16, 0.20), "seed": 42, "budget_seconds": 60.0,
        "n_jobs": 1, "estimator_list": ["rf", "lrl2"], "resource_boundary": "search-fit-v1",
    }
    assert validate_comparison_fairness(base, dict(base))["is_fair"] is True
    mismatch = validate_comparison_fairness(base, {**base, "budget_seconds": 120.0, "seed": 7})
    assert mismatch["is_fair"] is False
    assert len(mismatch["mismatches"]) == 2
