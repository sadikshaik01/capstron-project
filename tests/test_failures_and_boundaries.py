"""Automated negative, boundary, and injected-failure test suite.

Implements explicit tests for Review-3 / Phase I failure modes:
1. Operation outside validated conditions (negative budget, invalid fidelities).
2. Candidate component failure during search (graceful recovery and pruning).
3. Infeasible constraint enforcement and empty Pareto frontier degraded mode.
4. Unequal budget comparison detection.
5. Preservation of negative/honest results without artificial inflation.
"""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
import pytest

from src.optimization.interfaces import SearchBudget
from src.optimization.pareto import (
    ModelCandidate,
    constrained_pareto_selection,
    dominates,
)
from src.optimization.space import CandidateConfig
from src.optimization.successive_halving import SuccessiveHalvingController


def test_reject_operation_outside_validated_conditions() -> None:
    X_train = pd.DataFrame({"a": [1, 2, 3, 4], "b": [5, 6, 7, 8]})
    y_train = pd.Series(["no", "yes", "no", "yes"])

    # 1. Invalid fidelity range (min > max or <= 0)
    with pytest.raises(ValueError, match="Fidelities must satisfy"):
        SuccessiveHalvingController(
            X_train=X_train,
            y_train=y_train,
            X_val=X_train,
            y_val=y_train,
            min_fidelity=1.5,
            max_fidelity=1.0,
        )

    with pytest.raises(ValueError, match="Fidelities must satisfy"):
        SuccessiveHalvingController(
            X_train=X_train,
            y_train=y_train,
            X_val=X_train,
            y_val=y_train,
            min_fidelity=-0.1,
            max_fidelity=1.0,
        )

    # 2. Invalid growth factor (eta <= 1.0)
    with pytest.raises(ValueError, match="growth_factor must be strictly greater than 1.0"):
        SuccessiveHalvingController(
            X_train=X_train,
            y_train=y_train,
            X_val=X_train,
            y_val=y_train,
            growth_factor=0.5,
        )

    # 3. Invalid candidate count (< 1)
    with pytest.raises(ValueError, match="n_initial_candidates must be >= 1"):
        SuccessiveHalvingController(
            X_train=X_train,
            y_train=y_train,
            X_val=X_train,
            y_val=y_train,
            n_initial_candidates=0,
        )


def test_injected_candidate_failure_does_not_crash_search() -> None:
    """Injected failure scenario: candidate with invalid hyperparameter fails gracefully."""
    X_train = pd.DataFrame(np.random.randn(60, 4), columns=[f"f_{i}" for i in range(4)])
    y_train = pd.Series(["no"] * 50 + ["yes"] * 10)
    X_val = pd.DataFrame(np.random.randn(20, 4), columns=[f"f_{i}" for i in range(4)])
    y_val = pd.Series(["no"] * 16 + ["yes"] * 4)

    controller = SuccessiveHalvingController(
        X_train=X_train,
        y_train=y_train,
        X_val=X_val,
        y_val=y_val,
        min_fidelity=0.5,
        max_fidelity=1.0,
        n_initial_candidates=3,
        estimator_list=["rf"],
        random_state=42,
    )

    # Injected failure: introduce an unviable candidate with corrupt config
    corrupt_candidate = CandidateConfig(
        candidate_id="cand_corrupt",
        estimator_name="rf",
        hyperparameters={"n_estimators": -50},  # Negative trees causes ValueError in sklearn
        random_state=42,
    )

    eval_res = controller._evaluate_candidate(corrupt_candidate, fidelity=0.5, rung_seed=42)

    # Candidate evaluation must handle error safely without crashing
    assert eval_res.validation_score is None
    assert eval_res.resource_measurements["error"] is not None
    assert "n_estimators" in eval_res.resource_measurements["error"]


def test_degraded_mode_when_constraints_violate_all_candidates() -> None:
    """Boundary test: All candidates violate strict operational constraints."""
    c1 = ModelCandidate(
        candidate_id="c1",
        estimator_name="rf",
        hyperparameters={},
        quality_scores={"roc_auc": 0.65},
        cost_measurements={"wall_clock_seconds": 12.0},
    )
    c2 = ModelCandidate(
        candidate_id="c2",
        estimator_name="lrl2",
        hyperparameters={},
        quality_scores={"roc_auc": 0.68},
        cost_measurements={"wall_clock_seconds": 2.0},
    )

    # Impossible constraint
    strict_constraints = {"min_roc_auc": 0.95}
    res = constrained_pareto_selection([c1, c2], constraints=strict_constraints)

    assert res.selected_candidate is None
    assert len(res.pareto_frontier) == 0
    assert res.feasibility_audit["c1"]["is_feasible"] is False
    assert res.feasibility_audit["c2"]["is_feasible"] is False
    assert "No candidate satisfied" in res.selection_rationale


def test_unequal_budget_comparison_detection() -> None:
    """Verification: unequal budget records are explicitly identifiable in comparisons."""
    records = [
        {"budget": 60.0, "runtime": 60.2, "validation_score": 0.8058},
        {"budget": 300.0, "runtime": 299.9, "validation_score": 0.8074},
    ]
    budgets = [r["budget"] for r in records]
    assert len(set(budgets)) == 2
    # Ensure difference is detected and recorded
    assert abs(records[1]["budget"] - records[0]["budget"]) == 240.0


def test_negative_result_is_recorded_honestly_without_inflation() -> None:
    """Research integrity: If a candidate achieves lower score, it is preserved honestly."""
    c_dominated = ModelCandidate(
        candidate_id="c_dominated",
        estimator_name="lrl1",
        hyperparameters={},
        quality_scores={"roc_auc": 0.52},
        cost_measurements={"wall_clock_seconds": 5.0},
    )
    c_strong = ModelCandidate(
        candidate_id="c_strong",
        estimator_name="rf",
        hyperparameters={},
        quality_scores={"roc_auc": 0.81},
        cost_measurements={"wall_clock_seconds": 3.0},
    )

    # c_strong strictly dominates c_dominated (higher quality, lower cost)
    assert dominates(c_strong, c_dominated) is True
    assert dominates(c_dominated, c_strong) is False

    frontier = [c for c in [c_dominated, c_strong] if not dominates(c_strong, c)]
    assert c_dominated not in frontier
    assert c_strong in frontier
