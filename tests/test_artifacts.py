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
    save_model,
    save_predictions,
    to_jsonable,
    write_json,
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
