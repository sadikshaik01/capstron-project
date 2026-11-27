"""Comprehensive unit and integration tests for Multi-Fidelity Optimization & Constrained Selection."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from src.experiments.explainability import (
    compute_local_feature_ablation,
    compute_permutation_feature_importance,
    generate_explainable_selection_report,
    optimize_decision_threshold,
)
from sklearn.linear_model import LogisticRegression
from src.experiments.multifidelity_experiment import run_multifidelity_experiment
from src.optimization.interfaces import SearchBudget
from src.optimization.pareto import (
    ModelCandidate,
    compute_energy_carbon_proxy,
    constrained_pareto_selection,
    dominates,
    extract_pareto_frontier,
    select_knee_point,
)
from src.optimization.space import (
    create_estimator_from_config,
    sample_candidate_configs,
)
from src.optimization.successive_halving import SuccessiveHalvingController


@pytest.fixture
def sample_dataset(tmp_path: Path) -> Path:
    n_samples = 120
    np.random.seed(42)
    labels = ["no"] * 100 + ["yes"] * 20
    np.random.shuffle(labels)
    df = pd.DataFrame(
        {
            "age": np.random.randint(20, 70, size=n_samples),
            "job": np.random.choice(["admin.", "services", "blue-collar"], size=n_samples),
            "marital": np.random.choice(["married", "single"], size=n_samples),
            "education": np.random.choice(["secondary", "tertiary"], size=n_samples),
            "default": np.random.choice(["no", "yes"], size=n_samples),
            "balance": np.random.randint(-100, 2000, size=n_samples),
            "housing": np.random.choice(["no", "yes"], size=n_samples),
            "loan": np.random.choice(["no", "yes"], size=n_samples),
            "contact": np.random.choice(["cellular", "telephone"], size=n_samples),
            "day": np.random.randint(1, 30, size=n_samples),
            "month": np.random.choice(["may", "jun", "jul"], size=n_samples),
            "duration": np.random.randint(10, 400, size=n_samples),
            "campaign": np.random.randint(1, 5, size=n_samples),
            "pdays": np.random.choice([-1, 99], size=n_samples),
            "previous": np.random.randint(0, 3, size=n_samples),
            "poutcome": np.random.choice(["unknown", "failure", "success"], size=n_samples),
            "y": labels,
        }
    )
    p = tmp_path / "sample_bank.csv"
    df.to_csv(p, sep=";", index=False)
    return p


def test_candidate_sampling_is_deterministic_and_valid() -> None:
    cands_a = sample_candidate_configs(8, random_state=42)
    cands_b = sample_candidate_configs(8, random_state=42)

    assert len(cands_a) == 8
    assert [c.candidate_id for c in cands_a] == [c.candidate_id for c in cands_b]
    assert [c.hyperparameters for c in cands_a] == [c.hyperparameters for c in cands_b]

    # Verify estimators can be constructed
    for cand in cands_a:
        est = create_estimator_from_config(cand)
        assert hasattr(est, "fit")
        assert hasattr(est, "predict")


def test_successive_halving_progression_and_early_stopping() -> None:
    np.random.seed(42)
    X_train = pd.DataFrame(np.random.randn(80, 5), columns=[f"f_{i}" for i in range(5)])
    y_train = pd.Series(["no"] * 65 + ["yes"] * 15)
    X_val = pd.DataFrame(np.random.randn(30, 5), columns=[f"f_{i}" for i in range(5)])
    y_val = pd.Series(["no"] * 25 + ["yes"] * 5)

    controller = SuccessiveHalvingController(
        X_train=X_train,
        y_train=y_train,
        X_val=X_val,
        y_val=y_val,
        min_fidelity=0.25,
        max_fidelity=1.0,
        growth_factor=2.0,
        n_initial_candidates=4,
        estimator_list=["rf", "lrl2"],
        random_state=42,
    )

    budget = SearchBudget(wall_clock_seconds=10.0)
    result = controller.run(budget)

    assert result.selected_candidate_id is not None
    assert len(result.evaluations) >= 4

    # Verify early stopping status annotation
    statuses = [ev.resource_measurements.get("status") for ev in result.evaluations]
    assert "PROMOTED" in statuses or "COMPLETED" in statuses
    assert "STOPPED_EARLY" in statuses
    assert result.status == "completed"
    completed = [
        ev for ev in result.evaluations
        if ev.resource_measurements.get("status") == "COMPLETED"
    ]
    assert completed
    assert all(ev.fidelity["training_fraction"] == 1.0 for ev in completed)


def test_budget_overshoot_is_not_accepted_as_a_completed_search(monkeypatch: pytest.MonkeyPatch) -> None:
    X = pd.DataFrame(np.random.randn(30, 2), columns=["a", "b"])
    y = pd.Series(["no"] * 20 + ["yes"] * 10)
    controller = SuccessiveHalvingController(X, y, X, y, min_fidelity=1.0, n_initial_candidates=1)

    original = controller._evaluate_candidate
    def slow_evaluation(*args: object, **kwargs: object):
        import time
        time.sleep(0.02)
        return original(*args, **kwargs)
    monkeypatch.setattr(controller, "_evaluate_candidate", slow_evaluation)
    result = controller.run(SearchBudget(wall_clock_seconds=0.001))
    assert result.status == "budget_exceeded"
    assert result.selected_candidate_id is None


def test_pareto_dominance_and_frontier_extraction() -> None:
    # cand1: high quality (0.85), low cost (2.0) -> Dominates cand3
    c1 = ModelCandidate(
        candidate_id="c1",
        estimator_name="rf",
        hyperparameters={},
        quality_scores={"roc_auc": 0.85},
        cost_measurements={"wall_clock_seconds": 2.0},
    )
    # cand2: medium quality (0.80), very low cost (0.5) -> Non-dominated trade-off
    c2 = ModelCandidate(
        candidate_id="c2",
        estimator_name="lrl2",
        hyperparameters={},
        quality_scores={"roc_auc": 0.80},
        cost_measurements={"wall_clock_seconds": 0.5},
    )
    # cand3: lower quality (0.75), higher cost (4.0) -> Dominated by c1 and c2
    c3 = ModelCandidate(
        candidate_id="c3",
        estimator_name="et",
        hyperparameters={},
        quality_scores={"roc_auc": 0.75},
        cost_measurements={"wall_clock_seconds": 4.0},
    )

    assert dominates(c1, c3) is True
    assert dominates(c2, c3) is True
    assert dominates(c1, c2) is False
    assert dominates(c2, c1) is False

    frontier = extract_pareto_frontier([c1, c2, c3])
    frontier_ids = [c.candidate_id for c in frontier]
    assert "c1" in frontier_ids
    assert "c2" in frontier_ids
    assert "c3" not in frontier_ids


def test_constrained_selection_and_rejection_auditing() -> None:
    c1 = ModelCandidate(
        candidate_id="c1",
        estimator_name="rf",
        hyperparameters={},
        quality_scores={"roc_auc": 0.85},
        cost_measurements={"wall_clock_seconds": 15.0},
    )
    c2 = ModelCandidate(
        candidate_id="c2",
        estimator_name="lrl2",
        hyperparameters={},
        quality_scores={"roc_auc": 0.72},
        cost_measurements={"wall_clock_seconds": 2.0},
    )

    # Constraint: max runtime 5.0s -> rejects c1
    constraints = {"max_runtime_seconds": 5.0, "min_roc_auc": 0.70}
    res = constrained_pareto_selection([c1, c2], constraints=constraints)

    assert res.selected_candidate is not None
    assert res.selected_candidate.candidate_id == "c2"
    assert res.feasibility_audit["c1"]["is_feasible"] is False
    assert "runtime" in res.feasibility_audit["c1"]["rejection_reason"]


def test_empty_feasible_set_handling() -> None:
    c1 = ModelCandidate(
        candidate_id="c1",
        estimator_name="rf",
        hyperparameters={},
        quality_scores={"roc_auc": 0.60},
        cost_measurements={"wall_clock_seconds": 10.0},
    )
    # Impossible constraint
    res = constrained_pareto_selection([c1], constraints={"min_roc_auc": 0.99})
    assert res.selected_candidate is None
    assert res.pareto_frontier == []
    assert "No candidate satisfied" in res.selection_rationale


def test_energy_carbon_proxy_estimation() -> None:
    joules, grams, meta = compute_energy_carbon_proxy(runtime_seconds=10.0, mean_cpu_percent=50.0, logical_cpu_count=4)
    assert joules > 0.0
    assert grams > 0.0
    assert meta["is_measured"] is False
    assert meta["status"] == "proxy_estimated"
    assert "limitations" in meta

    # Test multi-core CPU% > 100% does not exceed max TDP and is normalized
    # 200% on a 4-core machine is 50% utilization: power = 15 + (65 - 15) * 0.5 = 40W -> 400J
    j_multicore, _, _ = compute_energy_carbon_proxy(
        runtime_seconds=10.0,
        mean_cpu_percent=200.0,
        logical_cpu_count=4,
        idle_power_watts=15.0,
        max_tdp_watts=65.0,
    )
    assert round(j_multicore, 1) == 400.0


def test_threshold_optimization_improves_recall() -> None:
    y_true = np.array(["no"] * 80 + ["yes"] * 20)
    # Probabilities for positive class are moderate (0.25 - 0.45)
    np.random.seed(42)
    probs = np.random.uniform(0.05, 0.45, size=100)
    # Give higher probabilities to true positives
    probs[80:] += 0.25

    opt_res = optimize_decision_threshold(y_true, probs, metric="f1", positive_label="yes")
    assert "optimal_threshold" in opt_res
    assert opt_res["optimal_threshold"] < 0.50
    # Recall at optimal threshold should be >= recall at default 0.50
    assert opt_res["validation_metrics_at_optimal"]["recall"] >= opt_res["validation_metrics_at_default_0_5"]["recall"]


def test_local_feature_ablation_is_dependency_free_and_explicitly_limited() -> None:
    features = np.array([[0.0, 1.0], [1.0, 0.0], [1.0, 1.0], [0.0, 0.0]])
    labels = np.array(["no", "yes", "yes", "no"])
    model = LogisticRegression(random_state=1).fit(features, labels)
    explanation = compute_local_feature_ablation(
        model, features, ["feature_a", "feature_b"], row_index=1, positive_label="yes"
    )
    assert explanation["status"] == "computed"
    assert explanation["method"] == "single_feature_zero_ablation"
    assert len(explanation["top_feature_sensitivities"]) == 2
    assert explanation["limitations"]


def test_run_multifidelity_experiment_integration(sample_dataset: Path, tmp_path: Path) -> None:
    results_dir = tmp_path / "results"
    cfg = {
        "project": {"name": "test-mf", "experiment_prefix": "test_mf"},
        "dataset": {
            "path": str(sample_dataset),
            "delimiter": ";",
            "target_column": "y",
            "excluded_features": ["duration"],
        },
        "split": {
            "train_size": 0.64,
            "validation_size": 0.16,
            "test_size": 0.20,
            "seed": 42,
        },
        "baseline": {
            "time_budget_seconds": 2.0,
            "metric": "roc_auc",
            "estimator_list": ["lrl1", "rf"],
        },
        "results": {"root_dir": str(results_dir), "save_plots": False},
    }

    res = run_multifidelity_experiment(
        config_input=cfg,
        repo_root=tmp_path,
        budget_seconds=3.0,
        n_initial_candidates=4,
        seed=42,
    )

    assert "experiment_id" in res
    assert "summary" in res
    assert "metrics" in res
    assert res["summary"]["task"] == "multifidelity_pareto_optimization"
    assert res["summary"]["test_roc_auc"] is not None
    assert res["manifest"]["configuration"]["multifidelity"]["n_jobs"] == 1
    assert res["manifest"]["evidence"]["classification"] == "historical_exploratory"
    assert res["metrics"]["energy_accounting"]["candidate_count"] == res["summary"]["number_of_trials"]
    assert Path(res["paths"]["metrics"]).exists()
    assert Path(res["paths"]["model"]).exists()


def test_run_multifidelity_experiment_with_dedicated_config_and_plots(sample_dataset: Path, tmp_path: Path) -> None:
    results_dir = tmp_path / "results_dedicated"
    cfg = {
        "project": {"name": "test-dedicated-mf", "experiment_prefix": "test_ded_mf"},
        "dataset": {
            "path": str(sample_dataset),
            "delimiter": ";",
            "target_column": "y",
            "excluded_features": ["duration"],
        },
        "split": {
            "train_size": 0.64,
            "validation_size": 0.16,
            "test_size": 0.20,
            "seed": 42,
        },
        "multifidelity": {
            "time_budget_seconds": 2.5,
            "n_initial_candidates": 3,
            "growth_factor": 2.0,
            "min_fidelity": 0.25,
            "max_fidelity": 1.0,
            "metric": "roc_auc",
            "estimator_list": ["lrl1", "rf"],
            "strategy": "knee_point",
            "constraints": {"min_roc_auc": 0.50},
        },
        "results": {"root_dir": str(results_dir), "save_plots": True},
    }

    res = run_multifidelity_experiment(
        config_input=cfg,
        repo_root=tmp_path,
        seed=42,
    )

    assert "experiment_id" in res
    assert res["summary"]["task"] == "multifidelity_pareto_optimization"
    assert res["metrics"]["selection_strategy"] == "knee_point"
    assert res["manifest"]["configuration"]["multifidelity"]["time_budget_seconds"] == 2.5
    assert res["manifest"]["split_manifest"]["split_manifest_sha256"]
    assert Path(res["paths"]["metrics"]).exists()
    assert Path(res["paths"]["model"]).exists()
    assert Path(res["paths"]["predictions"]).exists()
    assert Path(res["paths"]["manifest"]).exists()
    assert len(res["plots"]) >= 5
    for p in res["plots"]:
        assert Path(p).exists()
        assert Path(p).stat().st_size > 0


def test_generic_registered_dataset_runs_without_search_engine_special_case(tmp_path: Path) -> None:
    rng = np.random.default_rng(7)
    n_rows = 140
    frame = pd.DataFrame(
        {
            "income_band": rng.choice(["low", "medium", "high"], n_rows),
            "tenure": rng.integers(0, 20, n_rows),
            "subscribed": np.where(rng.random(n_rows) > 0.72, "yes", "no"),
        }
    )
    dataset_path = tmp_path / "future_dataset.csv"
    frame.to_csv(dataset_path, index=False)
    result = run_multifidelity_experiment(
        {
            "project": {"experiment_prefix": "generic_fixture"},
            "dataset": {
                "adapter": "generic",
                "path": str(dataset_path),
                "delimiter": ",",
                "target_column": "subscribed",
                "expected_columns": ["income_band", "tenure", "subscribed"],
                "allowed_target_values": ["no", "yes"],
            },
            "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 7},
            "multifidelity": {
                "time_budget_seconds": 4.0,
                "n_initial_candidates": 2,
                "min_fidelity": 0.5,
                "max_fidelity": 1.0,
                "growth_factor": 2.0,
                "estimator_list": ["lrl2"],
                "n_jobs": 1,
            },
            "results": {"root_dir": str(tmp_path / "generic_results"), "save_plots": False},
        },
        repo_root=tmp_path,
    )
    assert result["manifest"]["dataset"]["adapter"] == "generic"
    assert result["manifest"]["dataset"]["sha256"]

