"""Result storage and actual-output plotting helpers.

No plot in this module is generated from fabricated data. A plot is skipped when
the corresponding experiment measurements do not exist.
"""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping
import json

import joblib
import numpy as np
import pandas as pd


class _JSONEncoder(json.JSONEncoder):
    def default(self, value: Any) -> Any:  # noqa: D401 - standard JSON hook
        if is_dataclass(value):
            return asdict(value)
        if isinstance(value, Path):
            return str(value)
        if isinstance(value, np.generic):
            return value.item()
        if isinstance(value, np.ndarray):
            return value.tolist()
        if isinstance(value, set):
            return sorted(value)
        return super().default(value)


def to_jsonable(value: Any) -> Any:
    """Round-trip a value through the project JSON encoder."""
    return json.loads(json.dumps(value, cls=_JSONEncoder, allow_nan=False))


def write_json(path: str | Path, payload: Mapping[str, Any] | list[Any]) -> Path:
    """Write a human-readable, machine-readable JSON artifact."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, cls=_JSONEncoder, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    return output_path


def create_artifact_paths(results_root: str | Path, experiment_id: str) -> dict[str, Path]:
    """Create the stable O2 output layout for one experiment identifier."""
    root = Path(results_root)
    paths = {
        "root": root,
        "metrics": root / "metrics" / f"{experiment_id}.json",
        "manifest": root / "metrics" / f"{experiment_id}_manifest.json",
        "search_history": root / "logs" / experiment_id / "search_history.json",
        "flaml_log": root / "logs" / experiment_id / "flaml.log",
        "model": root / "models" / f"{experiment_id}.joblib",
        "predictions": root / "predictions" / f"{experiment_id}_test_predictions.csv",
        "plots": root / "plots" / experiment_id,
        "config": root / "logs" / experiment_id / "config.yaml",
    }
    for key, path in paths.items():
        if key in {"root", "plots"}:
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
    return paths


def save_model(path: str | Path, model_bundle: Mapping[str, Any]) -> Path:
    """Persist the fitted transformer and selected estimator as one joblib file."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(dict(model_bundle), output_path)
    return output_path


def save_predictions(path: str | Path, predictions: pd.DataFrame) -> Path:
    """Save test predictions with index-free, deterministic CSV formatting."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(output_path, index=False)
    return output_path


def _import_plotting():
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    return plt


def create_baseline_plots(
    output_dir: str | Path,
    classification_metrics: Mapping[str, Any],
    y_true: Iterable[Any],
    positive_scores: Iterable[float] | None,
    telemetry: Mapping[str, Any] | None,
    *,
    positive_label: Any = "yes",
    search_history: Iterable[Mapping[str, Any]] | None = None,
) -> list[Path]:
    """Generate only plots backed by measurements from the current run."""
    plt = _import_plotting()
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    metric_names = ("accuracy", "precision", "recall", "f1", "roc_auc")
    values = [classification_metrics.get(name) for name in metric_names]
    usable = [(name, float(value)) for name, value in zip(metric_names, values) if value is not None]
    if usable:
        labels, scores = zip(*usable)
        fig, axis = plt.subplots(figsize=(8, 4.5))
        bars = axis.bar(labels, scores, color="#2563eb")
        axis.set_ylim(0, 1)
        axis.set_ylabel("Score")
        axis.set_title("Selected model performance on the held-out test set")
        for bar, score in zip(bars, scores):
            axis.text(bar.get_x() + bar.get_width() / 2, score, f"{score:.3f}", ha="center", va="bottom")
        fig.tight_layout()
        path = output / "test_performance.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        saved.append(path)

    confusion = classification_metrics.get("confusion_matrix")
    labels = classification_metrics.get("labels")
    if confusion is not None and labels is not None:
        matrix = np.asarray(confusion)
        fig, axis = plt.subplots(figsize=(5.5, 4.8))
        image = axis.imshow(matrix, cmap="Blues")
        axis.figure.colorbar(image, ax=axis)
        axis.set_xticks(np.arange(len(labels)), labels=labels)
        axis.set_yticks(np.arange(len(labels)), labels=labels)
        axis.set_xlabel("Predicted label")
        axis.set_ylabel("True label")
        axis.set_title("Held-out test confusion matrix")
        for row in range(matrix.shape[0]):
            for column in range(matrix.shape[1]):
                axis.text(column, row, str(matrix[row, column]), ha="center", va="center")
        fig.tight_layout()
        path = output / "confusion_matrix.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        saved.append(path)

    score_values = None if positive_scores is None else np.asarray(list(positive_scores), dtype=float)
    true_values = np.asarray(list(y_true))
    if score_values is not None and score_values.size == true_values.size and score_values.size > 0:
        bins = np.linspace(0.0, 1.0, 11)
        bin_ids = np.clip(np.digitize(score_values, bins, right=True) - 1, 0, 9)
        observed: list[float] = []
        predicted: list[float] = []
        for bin_id in range(10):
            mask = bin_ids == bin_id
            if np.any(mask):
                observed.append(float(np.mean(true_values[mask] == positive_label)))
                predicted.append(float(np.mean(score_values[mask])))
        if observed:
            fig, axis = plt.subplots(figsize=(5.5, 4.8))
            axis.plot([0, 1], [0, 1], "--", color="#6b7280", label="Perfect calibration")
            axis.plot(predicted, observed, marker="o", color="#2563eb", label="Selected model")
            axis.set_xlabel("Mean predicted probability")
            axis.set_ylabel("Observed positive rate")
            axis.set_title("Held-out test calibration")
            axis.set_xlim(0, 1)
            axis.set_ylim(0, 1)
            axis.legend()
            fig.tight_layout()
            path = output / "calibration_curve.png"
            fig.savefig(path, dpi=160)
            plt.close(fig)
            saved.append(path)

    if telemetry:
        wall = telemetry.get("wall_clock_seconds")
        cpu = telemetry.get("mean_cpu_percent")
        memory = telemetry.get("peak_memory_mb")
        if any(value is not None for value in (wall, cpu, memory)):
            fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
            for axis, label, value, color in zip(
                axes,
                ("Wall-clock seconds", "Mean CPU %", "Peak memory MB"),
                (wall, cpu, memory),
                ("#0f766e", "#7c3aed", "#ea580c"),
            ):
                if value is not None:
                    axis.bar([label], [float(value)], color=color)
                    axis.text(0, float(value), f"{float(value):.2f}", ha="center", va="bottom")
                axis.set_xticks([])
                axis.set_title(label)
            fig.suptitle("Measured resource telemetry")
            fig.tight_layout()
            path = output / "resource_usage.png"
            fig.savefig(path, dpi=160)
            plt.close(fig)
            saved.append(path)

    history = list(search_history or [])
    points: list[tuple[float, float]] = []
    for record in history:
        elapsed = record.get("elapsed_seconds")
        score = record.get("validation_score")
        if isinstance(elapsed, (int, float)) and isinstance(score, (int, float)):
            points.append((float(elapsed), float(score)))
    if points:
        points.sort()
        fig, axis = plt.subplots(figsize=(7, 4.5))
        x_values, y_values = zip(*points)
        axis.plot(x_values, y_values, marker="o", color="#2563eb")
        axis.set_xlabel("Search time (seconds)")
        axis.set_ylabel("Validation score")
        axis.set_title("Validation score versus search time")
        fig.tight_layout()
        path = output / "validation_score_vs_search_time.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        saved.append(path)

    return saved


def create_budget_comparison_plot(
    output_path: str | Path,
    records: Iterable[Mapping[str, Any]],
) -> Path | None:
    """Plot actual multi-budget records once such experiments have been run.

    A single-budget O2 run deliberately does not produce a misleading
    "budget-versus" chart.
    """
    points = [
        (float(record["budget"]), float(record["best_validation_score"]))
        for record in records
        if isinstance(record.get("budget"), (int, float))
        and isinstance(record.get("best_validation_score"), (int, float))
    ]
    if len(points) < 2:
        return None
    points.sort()
    plt = _import_plotting()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axis = plt.subplots(figsize=(7, 4.5))
    x_values, y_values = zip(*points)
    axis.plot(x_values, y_values, marker="o", color="#2563eb")
    axis.set_xlabel("Configured search budget (seconds)")
    axis.set_ylabel("Best validation score")
    axis.set_title("Budget versus best validation score")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path
