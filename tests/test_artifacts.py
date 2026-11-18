"""Unit tests for artifact paths, model serialization, prediction saving, and plot generation."""

from __future__ import annotations

from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import pytest

from src.experiments.artifacts import (
    create_artifact_paths,
    create_baseline_plots,
    create_budget_comparison_plot,
    create_calibration_plot,
    create_confusion_matrix_plot,
    create_feature_importance_plot,
    create_multifidelity_plots,
    create_pareto_frontier_plot,
    create_roc_curve_plot,
    create_test_performance_plot,
    save_model,
    save_predictions,
    to_jsonable,
    write_json,
)
from scripts.generate_comparison_plots import (
    generate_baseline_budget_comparison_chart,
    generate_baseline_vs_multifidelity_dashboard,
)


def test_artifact_paths_and_json_writing(tmp_path: Path) -> None:
    paths = create_artifact_paths(tmp_path, "exp_test_001")
    assert paths["metrics"].parent.exists()
    assert paths["plots"].exists()

    data = {
        "num": np.int64(42),
        "flt": np.float64(3.1415),
        "arr": np.array([1, 2, 3]),
    }
    jsonable = to_jsonable(data)
    assert jsonable == {"num": 42, "flt": 3.1415, "arr": [1, 2, 3]}

    out_file = write_json(paths["metrics"], data)
    assert out_file.exists()


def test_save_model_and_predictions(tmp_path: Path) -> None:
    model_path = tmp_path / "model.joblib"
    bundle = {"model_name": "rf", "weights": [1, 2, 3]}
    saved_path = save_model(model_path, bundle)
    assert saved_path.exists()
    loaded = joblib.load(saved_path)
    assert loaded == bundle

    pred_path = tmp_path / "preds.csv"
    df = pd.DataFrame({"y_true": ["no", "yes"], "y_pred": ["no", "yes"]})
    save_predictions(pred_path, df)
    loaded_df = pd.read_csv(pred_path)
    assert len(loaded_df) == 2
    assert list(loaded_df.columns) == ["y_true", "y_pred"]


def test_create_baseline_plots(tmp_path: Path) -> None:
    plot_dir = tmp_path / "plots"
    metrics = {
        "accuracy": 0.88,
        "precision": 0.65,
        "recall": 0.40,
        "f1": 0.50,
        "roc_auc": 0.79,
        "confusion_matrix": [[80, 10], [5, 15]],
        "labels": ["no", "yes"],
    }
    y_true = ["no"] * 80 + ["yes"] * 20
    pos_scores = [0.1] * 80 + [0.8] * 20
    telemetry = {
        "wall_clock_seconds": 60.0,
        "mean_cpu_percent": 45.0,
        "peak_memory_mb": 256.0,
    }
    history = [
        {"elapsed_seconds": 10.0, "validation_score": 0.75},
        {"elapsed_seconds": 25.0, "validation_score": 0.78},
        {"elapsed_seconds": 50.0, "validation_score": 0.81},
    ]

    plots = create_baseline_plots(
        output_dir=plot_dir,
        classification_metrics=metrics,
        y_true=y_true,
        positive_scores=pos_scores,
        telemetry=telemetry,
        positive_label="yes",
        search_history=history,
    )
    assert len(plots) >= 4
    for p in plots:
        assert p.exists()
        assert p.stat().st_size > 0


def test_budget_comparison_plot(tmp_path: Path) -> None:
    out_file = tmp_path / "budget_vs_score.png"
    records = [
        {"budget": 60, "best_validation_score": 0.77},
        {"budget": 120, "best_validation_score": 0.79},
        {"budget": 300, "best_validation_score": 0.81},
    ]
    path = create_budget_comparison_plot(out_file, records)
    assert path is not None
    assert path.exists()
    assert path.stat().st_size > 0


def test_create_test_performance_plot(tmp_path: Path) -> None:
    out_file = tmp_path / "test_perf.png"
    default_metrics = {"accuracy": 0.89, "precision": 0.65, "recall": 0.24, "f1": 0.35, "roc_auc": 0.80}
    optimal_metrics = {"accuracy": 0.88, "precision": 0.48, "recall": 0.47, "f1": 0.48, "roc_auc": 0.80}

    p = create_test_performance_plot(
        out_file,
        test_metrics=default_metrics,
        optimal_metrics=optimal_metrics,
        optimal_threshold=0.259,
    )
    assert p is not None
    assert p.exists()
    assert p.stat().st_size > 0


def test_create_confusion_matrix_plot(tmp_path: Path) -> None:
    out_file = tmp_path / "conf_mat.png"
    cm = [[7439, 546], [556, 502]]
    p = create_confusion_matrix_plot(out_file, cm, labels=["no", "yes"])
    assert p is not None
    assert p.exists()
    assert p.stat().st_size > 0


def test_create_roc_curve_plot(tmp_path: Path) -> None:
    out_file = tmp_path / "roc.png"
    np.random.seed(42)
    y_true = ["no"] * 80 + ["yes"] * 20
    scores = np.random.uniform(0.0, 0.4, 80).tolist() + np.random.uniform(0.3, 0.9, 20).tolist()

    p = create_roc_curve_plot(
        out_file,
        y_true=y_true,
        positive_scores=scores,
        positive_label="yes",
        operating_thresholds={"Default": 0.50, "Optimal": 0.25},
    )
    assert p is not None
    assert p.exists()
    assert p.stat().st_size > 0


def test_create_calibration_plot(tmp_path: Path) -> None:
    out_file = tmp_path / "calibration.png"
    cal_dict = {
        "expected_calibration_error": 0.014,
        "bins": [
            {"count": 100, "mean_predicted_probability": 0.05, "observed_frequency": 0.052},
            {"count": 50, "mean_predicted_probability": 0.25, "observed_frequency": 0.28},
            {"count": 30, "mean_predicted_probability": 0.75, "observed_frequency": 0.71},
        ],
    }
    p = create_calibration_plot(out_file, calibration_dict=cal_dict, positive_label="yes")
    assert p is not None
    assert p.exists()
    assert p.stat().st_size > 0


def test_create_feature_importance_plot(tmp_path: Path) -> None:
    out_file = tmp_path / "feat_imp.png"
    fi_data = {
        "scoring": "roc_auc",
        "top_features": [
            {"feature": "contact_unknown", "importance_mean": 0.033, "importance_std": 0.001},
            {"feature": "day", "importance_mean": 0.031, "importance_std": 0.001},
            {"feature": "age", "importance_mean": 0.016, "importance_std": 0.005},
        ],
    }
    p = create_feature_importance_plot(out_file, fi_data, top_n=3)
    assert p is not None
    assert p.exists()
    assert p.stat().st_size > 0


def test_create_pareto_frontier_plot(tmp_path: Path) -> None:
    out_file = tmp_path / "pareto.png"
    candidates = [
        {"candidate_id": "c1", "estimator_name": "lrl1", "quality_scores": {"roc_auc": 0.55}, "cost_measurements": {"wall_clock_seconds": 1.0}},
        {"candidate_id": "c2", "estimator_name": "rf", "quality_scores": {"roc_auc": 0.79}, "cost_measurements": {"wall_clock_seconds": 0.4}},
        {"candidate_id": "c3", "estimator_name": "extra_tree", "quality_scores": {"roc_auc": 0.78}, "cost_measurements": {"wall_clock_seconds": 0.3}},
    ]
    p = create_pareto_frontier_plot(
        out_file,
        candidates=candidates,
        frontier_ids=["c2", "c3"],
        selected_id="c2",
    )
    assert p is not None
    assert p.exists()
    assert p.stat().st_size > 0


def test_create_multifidelity_plots_suite(tmp_path: Path) -> None:
    out_dir = tmp_path / "mf_plots"
    test_metrics = {
        "accuracy": 0.89,
        "precision": 0.65,
        "recall": 0.24,
        "f1": 0.35,
        "roc_auc": 0.80,
        "confusion_matrix": [[700, 50], [80, 20]],
        "labels": ["no", "yes"],
    }
    opt_metrics = {
        "accuracy": 0.88,
        "precision": 0.48,
        "recall": 0.47,
        "f1": 0.48,
        "roc_auc": 0.80,
    }
    y_true = ["no"] * 80 + ["yes"] * 20
    scores = [0.1] * 80 + [0.8] * 20
    fi = {"top_features": [{"feature": "age", "importance_mean": 0.02, "importance_std": 0.001}]}
    cands = [
        {"candidate_id": "c1", "estimator_name": "rf", "quality_scores": {"roc_auc": 0.80}, "cost_measurements": {"wall_clock_seconds": 0.5}},
    ]
    history = [{"elapsed_seconds": 1.0, "validation_score": 0.75}]

    plots = create_multifidelity_plots(
        output_dir=out_dir,
        test_metrics=test_metrics,
        test_metrics_optimal=opt_metrics,
        y_true=y_true,
        positive_scores=scores,
        feature_importance=fi,
        pareto_candidates=cands,
        frontier_ids=["c1"],
        selected_id="c1",
        search_history=history,
        optimal_threshold=0.259,
    )

    assert len(plots) >= 6
    for p in plots:
        assert p.exists()
        assert p.stat().st_size > 0


def test_generate_comparison_dashboard(tmp_path: Path) -> None:
    out_plot = tmp_path / "comparison.png"
    out_budget = tmp_path / "budget_scaling.png"
    df = pd.DataFrame(
        [
            {
                "experiment_id": "b60",
                "task": "binary_classification",
                "budget": 60.0,
                "runtime": 60.2,
                "memory_usage": 304.8,
                "test_roc_auc": 0.806,
                "test_accuracy": 0.893,
                "test_recall": 0.196,
                "test_recall_optimal_thresh": 0.561,
                "number_of_trials": 16,
                "validation_score": 0.8058,
            },
            {
                "experiment_id": "b120",
                "task": "binary_classification",
                "budget": 120.0,
                "runtime": 120.7,
                "memory_usage": 308.5,
                "test_roc_auc": 0.806,
                "test_accuracy": 0.893,
                "test_recall": 0.196,
                "test_recall_optimal_thresh": 0.561,
                "number_of_trials": 16,
                "validation_score": 0.8058,
            },
            {
                "experiment_id": "mf60",
                "task": "multifidelity_pareto_optimization",
                "budget": 60.0,
                "runtime": 14.8,
                "memory_usage": 229.2,
                "test_roc_auc": 0.797,
                "test_accuracy": 0.896,
                "test_recall": 0.238,
                "test_recall_optimal_thresh": 0.474,
                "number_of_trials": 22,
                "validation_score": 0.795,
                "energy_proxy_joules": 19.62,
                "carbon_proxy_grams": 0.0026,
            },
        ]
    )

    p1 = generate_baseline_vs_multifidelity_dashboard(df, out_plot)
    assert p1 is not None
    assert p1.exists()
    assert p1.stat().st_size > 0

    p2 = generate_baseline_budget_comparison_chart(df, out_budget)
    assert p2 is not None
    assert p2.exists()
    assert p2.stat().st_size > 0

