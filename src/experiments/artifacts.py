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
    axis.plot(x_values, y_values, marker="o", color="#2563eb", lw=2)
    axis.set_xlabel("Configured search budget (seconds)")
    axis.set_ylabel("Best validation score")
    axis.set_title("Budget versus best validation score")
    axis.grid(True, linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def create_test_performance_plot(
    output_path: str | Path,
    test_metrics: Mapping[str, Any],
    optimal_metrics: Mapping[str, Any] | None = None,
    *,
    optimal_threshold: float | None = None,
    title: str = "Held-Out Test Performance",
) -> Path | None:
    """Generate a clean bar chart comparing default and optimal decision threshold performance."""
    metric_names = ("accuracy", "precision", "recall", "f1", "roc_auc")
    metric_labels = ("Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC")

    default_vals = [test_metrics.get(m) for m in metric_names]
    if all(v is None for v in default_vals):
        return None

    plt = _import_plotting()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, axis = plt.subplots(figsize=(8.5, 4.8))
    x = np.arange(len(metric_names))

    if optimal_metrics is not None:
        opt_vals = [optimal_metrics.get(m) for m in metric_names]
        width = 0.35
        th_opt_str = f"th* = {optimal_threshold:.3f}" if optimal_threshold is not None else "Optimal th*"

        bars_def = axis.bar(x - width / 2, [float(v or 0.0) for v in default_vals], width, label="Default Threshold (th=0.50)", color="#3b82f6")
        bars_opt = axis.bar(x + width / 2, [float(v or 0.0) for v in opt_vals], width, label=f"Validation-Tuned ({th_opt_str})", color="#10b981")

        for bar in bars_def:
            h = bar.get_height()
            if h > 0:
                axis.text(bar.get_x() + bar.get_width() / 2, h + 0.015, f"{h:.3f}", ha="center", va="bottom", fontsize=8.5, rotation=0)
        for bar in bars_opt:
            h = bar.get_height()
            if h > 0:
                axis.text(bar.get_x() + bar.get_width() / 2, h + 0.015, f"{h:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#065f46")

        axis.legend(loc="upper right", framealpha=0.9)
    else:
        width = 0.5
        bars = axis.bar(x, [float(v or 0.0) for v in default_vals], width, color="#2563eb", label="Held-Out Test Score")
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                axis.text(bar.get_x() + bar.get_width() / 2, h + 0.015, f"{h:.3f}", ha="center", va="bottom", fontsize=9)
        axis.legend(loc="upper right", framealpha=0.9)

    axis.set_xticks(x)
    axis.set_xticklabels(metric_labels, fontsize=10)
    axis.set_ylim(0, 1.1)
    axis.set_ylabel("Score", fontsize=11)
    axis.set_title(title, fontsize=12, fontweight="bold")
    axis.grid(True, axis="y", linestyle="--", alpha=0.5)

    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def create_confusion_matrix_plot(
    output_path: str | Path,
    confusion_matrix: Any,
    labels: Sequence[str] = ("no", "yes"),
    *,
    title: str = "Held-Out Test Confusion Matrix",
) -> Path | None:
    """Generate an annotated confusion matrix heatmap."""
    if confusion_matrix is None:
        return None

    matrix = np.asarray(confusion_matrix)
    if matrix.ndim != 2:
        return None

    plt = _import_plotting()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, axis = plt.subplots(figsize=(5.5, 4.8))
    im = axis.imshow(matrix, cmap="Blues", interpolation="nearest")
    fig.colorbar(im, ax=axis, fraction=0.046, pad=0.04)

    axis.set_xticks(np.arange(len(labels)))
    axis.set_yticks(np.arange(len(labels)))
    axis.set_xticklabels(labels, fontsize=10)
    axis.set_yticklabels(labels, fontsize=10)
    axis.set_xlabel("Predicted Label", fontsize=11)
    axis.set_ylabel("True Label", fontsize=11)
    axis.set_title(title, fontsize=12, fontweight="bold")

    threshold = matrix.max() / 2.0
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = int(matrix[i, j])
            color = "white" if matrix[i, j] > threshold else "black"
            axis.text(j, i, f"{val:,}", ha="center", va="center", color=color, fontsize=11, fontweight="bold")

    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def create_roc_curve_plot(
    output_path: str | Path,
    y_true: Iterable[Any],
    positive_scores: Iterable[float],
    *,
    positive_label: Any = "yes",
    roc_auc: float | None = None,
    operating_thresholds: Mapping[str, float] | None = None,
    title: str = "Receiver Operating Characteristic (ROC) Curve",
) -> Path | None:
    """Plot empirical ROC curve with operating points for default vs. tuned thresholds."""
    y_list = list(y_true)
    score_list = list(positive_scores)
    if not y_list or len(y_list) != len(score_list):
        return None

    from sklearn.metrics import auc, roc_curve

    y_binary = np.asarray([1 if val == positive_label else 0 for val in y_list])
    scores = np.asarray(score_list, dtype=float)

    fpr, tpr, thresholds = roc_curve(y_binary, scores)
    computed_auc = float(auc(fpr, tpr)) if roc_auc is None else float(roc_auc)

    plt = _import_plotting()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, axis = plt.subplots(figsize=(6.5, 5.5))
    axis.plot(fpr, tpr, color="#2563eb", lw=2.5, label=f"Selected Model (ROC-AUC = {computed_auc:.4f})")
    axis.plot([0, 1], [0, 1], color="#94a3b8", lw=1.5, linestyle="--", label="Random Classifier (AUC = 0.5000)")

    # Plot operating thresholds if provided
    if operating_thresholds:
        colors = ["#dc2626", "#16a34a", "#d97706", "#7c3aed"]
        for idx, (label, th_val) in enumerate(operating_thresholds.items()):
            c_idx = np.argmin(np.abs(thresholds - float(th_val)))
            pt_fpr, pt_tpr = fpr[c_idx], tpr[c_idx]
            pt_color = colors[idx % len(colors)]
            axis.scatter([pt_fpr], [pt_tpr], color=pt_color, s=80, zorder=5, label=f"{label} (th={th_val:.3f}: TPR={pt_tpr:.3f}, FPR={pt_fpr:.3f})")

    axis.set_xlim([0.0, 1.0])
    axis.set_ylim([0.0, 1.05])
    axis.set_xlabel("False Positive Rate (1 - Specificity)", fontsize=11)
    axis.set_ylabel("True Positive Rate (Recall / Sensitivity)", fontsize=11)
    axis.set_title(title, fontsize=12, fontweight="bold")
    axis.legend(loc="lower right", fontsize=8.5, framealpha=0.9)
    axis.grid(True, linestyle="--", alpha=0.5)

    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def create_calibration_plot(
    output_path: str | Path,
    *,
    y_true: Iterable[Any] | None = None,
    positive_scores: Iterable[float] | None = None,
    calibration_dict: Mapping[str, Any] | None = None,
    positive_label: Any = "yes",
    title: str = "Probability Calibration (Reliability Diagram)",
) -> Path | None:
    """Plot reliability diagram comparing predicted probability with empirical frequency."""
    observed: list[float] = []
    predicted: list[float] = []
    ece: float | None = None

    if calibration_dict is not None and "bins" in calibration_dict:
        bins = calibration_dict.get("bins", [])
        for b in bins:
            if b.get("count", 0) > 0 and b.get("mean_predicted_probability") is not None and b.get("observed_frequency") is not None:
                predicted.append(float(b["mean_predicted_probability"]))
                observed.append(float(b["observed_frequency"]))
        ece = calibration_dict.get("expected_calibration_error")
    elif y_true is not None and positive_scores is not None:
        y_arr = np.asarray(list(y_true))
        s_arr = np.asarray(list(positive_scores), dtype=float)
        if s_arr.size == y_arr.size and s_arr.size > 0:
            bin_edges = np.linspace(0.0, 1.0, 11)
            bin_ids = np.clip(np.digitize(s_arr, bin_edges, right=True) - 1, 0, 9)
            for bin_id in range(10):
                mask = bin_ids == bin_id
                if np.any(mask):
                    observed.append(float(np.mean(y_arr[mask] == positive_label)))
                    predicted.append(float(np.mean(s_arr[mask])))

    if not observed or not predicted:
        return None

    plt = _import_plotting()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, axis = plt.subplots(figsize=(6.0, 5.2))
    axis.plot([0, 1], [0, 1], linestyle="--", color="#94a3b8", lw=1.5, label="Perfect Calibration")

    lbl = "Model Probabilities"
    if ece is not None:
        lbl += f" (ECE = {float(ece):.4f})"
    axis.plot(predicted, observed, marker="o", color="#2563eb", lw=2, markersize=6, label=lbl)

    axis.set_xlabel("Mean Predicted Probability", fontsize=11)
    axis.set_ylabel("Empirical Positive Proportion", fontsize=11)
    axis.set_title(title, fontsize=12, fontweight="bold")
    axis.set_xlim([0.0, 1.0])
    axis.set_ylim([0.0, 1.0])
    axis.legend(loc="upper left", framealpha=0.9)
    axis.grid(True, linestyle="--", alpha=0.5)

    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def create_feature_importance_plot(
    output_path: str | Path,
    feature_importance: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    *,
    top_n: int = 15,
    title: str = "Permutation Feature Importance (Validation Split)",
) -> Path | None:
    """Generate a horizontal bar chart of top influential features with variance error bars."""
    items: list[dict[str, Any]] = []
    scoring = "roc_auc"

    if isinstance(feature_importance, Mapping):
        scoring = feature_importance.get("scoring", scoring)
        top = feature_importance.get("top_features")
        if isinstance(top, list):
            items = list(top)
        else:
            items = [
                {"feature": k, "importance_mean": v, "importance_std": 0.0}
                for k, v in feature_importance.items()
                if isinstance(v, (int, float))
            ]
    elif isinstance(feature_importance, Sequence):
        items = list(feature_importance)

    if not items:
        return None

    # Filter and sort
    valid_items = [
        item for item in items
        if isinstance(item, dict) and "feature" in item and "importance_mean" in item
    ]
    if not valid_items:
        return None

    valid_items.sort(key=lambda x: float(x.get("importance_mean", 0.0)), reverse=True)
    selected = valid_items[:top_n]
    # Reverse for bottom-to-top plotting in barh
    selected.reverse()

    feat_names = [d["feature"].replace("categorical__", "").replace("numeric__", "") for d in selected]
    means = [float(d.get("importance_mean", 0.0)) for d in selected]
    stds = [float(d.get("importance_std", 0.0)) for d in selected]

    plt = _import_plotting()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, axis = plt.subplots(figsize=(8.0, max(4.5, len(selected) * 0.32)))
    y_pos = np.arange(len(feat_names))

    axis.barh(y_pos, means, xerr=stds, capsize=3, color="#0284c7", edgecolor="#0369a1", alpha=0.85)
    axis.set_yticks(y_pos)
    axis.set_yticklabels(feat_names, fontsize=9.5)
    axis.set_xlabel(f"Mean Drop in Validation {scoring.upper()} (± 1 Std)", fontsize=10.5)
    axis.set_title(title, fontsize=11.5, fontweight="bold")
    axis.grid(True, axis="x", linestyle="--", alpha=0.5)

    # Annotate bar tips
    for y, m in zip(y_pos, means):
        if m > 0:
            axis.text(m + 0.001, y, f"{m:.3f}", va="center", ha="left", fontsize=8.5, color="#1e293b")

    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def create_pareto_frontier_plot(
    output_path: str | Path,
    candidates: Sequence[Any],
    *,
    frontier_ids: Sequence[str] | None = None,
    selected_id: str | None = None,
    quality_metric: str = "roc_auc",
    cost_metric: str = "wall_clock_seconds",
    title: str = "Constrained Pareto Frontier: Quality vs. Cost Trade-Off",
) -> Path | None:
    """Plot evaluated candidate models, non-dominated frontier, and the selected knee point."""
    if not candidates:
        return None

    frontier_set = set(frontier_ids or [])
    parsed: list[dict[str, Any]] = []

    for c in candidates:
        if hasattr(c, "to_dict"):
            d = c.to_dict()
        elif isinstance(c, dict):
            d = dict(c)
        else:
            continue

        cid = d.get("candidate_id") or "unknown"
        est_name = d.get("estimator_name") or d.get("family") or cid
        q_scores = d.get("quality_scores", {})
        c_meas = d.get("cost_measurements", {})

        q = q_scores.get(quality_metric) or d.get("validation_score")
        cost = c_meas.get(cost_metric) or d.get("elapsed_seconds") or d.get("runtime_seconds")

        if q is not None and cost is not None:
            parsed.append(
                {
                    "candidate_id": cid,
                    "estimator_name": est_name,
                    "quality": float(q),
                    "cost": float(cost),
                    "is_frontier": cid in frontier_set,
                    "is_selected": cid == selected_id,
                }
            )

    if not parsed:
        return None

    plt = _import_plotting()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    fig, axis = plt.subplots(figsize=(8.0, 5.5))

    # 1. Dominated / unselected candidates
    dominated = [p for p in parsed if not p["is_frontier"] and not p["is_selected"]]
    if dominated:
        axis.scatter(
            [p["cost"] for p in dominated],
            [p["quality"] for p in dominated],
            color="#94a3b8",
            alpha=0.6,
            s=55,
            edgecolors="#64748b",
            label="Dominated / Pruned Candidates",
            zorder=3,
        )

    # 2. Non-dominated frontier candidates
    frontier = [p for p in parsed if p["is_frontier"]]
    if frontier:
        frontier.sort(key=lambda p: p["cost"])
        fx = [p["cost"] for p in frontier]
        fy = [p["quality"] for p in frontier]
        axis.plot(fx, fy, linestyle="--", color="#0284c7", lw=1.5, alpha=0.8, zorder=4)
        axis.scatter(fx, fy, color="#0284c7", s=90, marker="D", edgecolors="#0369a1", label="Feasible Pareto Frontier", zorder=5)

    # 3. Selected knee point
    selected = [p for p in parsed if p["is_selected"]]
    if not selected and selected_id:
        selected = [p for p in parsed if p["candidate_id"] == selected_id]
    if selected:
        sel = selected[0]
        axis.scatter([sel["cost"]], [sel["quality"]], color="#ea580c", s=250, marker="*", edgecolors="#9a3412", lw=1.5, label=f"Selected Knee-Point ({sel['estimator_name']})", zorder=6)
        axis.annotate(
            f"Knee-Point: {sel['estimator_name']}\nROC-AUC: {sel['quality']:.4f}\nTime: {sel['cost']:.2f}s",
            xy=(sel["cost"], sel["quality"]),
            xytext=(sel["cost"] * 1.05 + 0.1, sel["quality"] - 0.03),
            bbox=dict(boxstyle="round,pad=0.4", fc="#fff7ed", ec="#ea580c", alpha=0.9),
            arrowprops=dict(arrowstyle="->", color="#ea580c", lw=1.5),
            fontsize=9,
            fontweight="bold",
            zorder=7,
        )

    axis.set_xlabel(f"Computational Cost ({cost_metric.replace('_', ' ').title()})", fontsize=11)
    axis.set_ylabel(f"Predictive Quality ({quality_metric.replace('_', '-').upper()})", fontsize=11)
    axis.set_title(title, fontsize=12, fontweight="bold")
    axis.legend(loc="lower right", framealpha=0.9, fontsize=9)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        try:
            fig.tight_layout()
        except Exception:
            pass
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def create_multifidelity_plots(
    output_dir: str | Path,
    test_metrics: Mapping[str, Any],
    *,
    test_metrics_optimal: Mapping[str, Any] | None = None,
    y_true: Iterable[Any] | None = None,
    positive_scores: Iterable[float] | None = None,
    calibration_data: Mapping[str, Any] | None = None,
    feature_importance: Mapping[str, Any] | Sequence[Mapping[str, Any]] | None = None,
    pareto_candidates: Sequence[Any] | None = None,
    frontier_ids: Sequence[str] | None = None,
    selected_id: str | None = None,
    search_history: Iterable[Mapping[str, Any]] | None = None,
    positive_label: Any = "yes",
    optimal_threshold: float | None = None,
) -> list[Path]:
    """Generate the full diagnostic plot suite for a multi-fidelity experiment."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # 1. Test performance plot (Default vs Optimal threshold)
    p_perf = create_test_performance_plot(
        output / "test_performance.png",
        test_metrics=test_metrics,
        optimal_metrics=test_metrics_optimal,
        optimal_threshold=optimal_threshold,
    )
    if p_perf:
        saved.append(p_perf)

    # 2. Confusion matrix
    conf_mat = test_metrics.get("confusion_matrix")
    labels = test_metrics.get("labels", ["no", "yes"])
    p_cm = create_confusion_matrix_plot(output / "confusion_matrix.png", conf_mat, labels)
    if p_cm:
        saved.append(p_cm)

    # 3. ROC Curve
    if y_true is not None and positive_scores is not None:
        thresholds_dict: dict[str, float] = {"Default": 0.50}
        if optimal_threshold is not None:
            thresholds_dict["Optimal"] = float(optimal_threshold)
        p_roc = create_roc_curve_plot(
            output / "roc_curve.png",
            y_true=y_true,
            positive_scores=positive_scores,
            positive_label=positive_label,
            roc_auc=test_metrics.get("roc_auc"),
            operating_thresholds=thresholds_dict,
        )
        if p_roc:
            saved.append(p_roc)

    # 4. Calibration Curve
    p_cal = create_calibration_plot(
        output / "calibration_curve.png",
        y_true=y_true,
        positive_scores=positive_scores,
        calibration_dict=calibration_data,
        positive_label=positive_label,
    )
    if p_cal:
        saved.append(p_cal)

    # 5. Feature Importance
    if feature_importance:
        p_fi = create_feature_importance_plot(output / "feature_importance.png", feature_importance)
        if p_fi:
            saved.append(p_fi)

    # 6. Pareto Frontier
    if pareto_candidates:
        p_pf = create_pareto_frontier_plot(
            output / "pareto_frontier.png",
            candidates=pareto_candidates,
            frontier_ids=frontier_ids,
            selected_id=selected_id,
        )
        if p_pf:
            saved.append(p_pf)

    # 7. Search trajectory / Regret
    hist_points: list[tuple[float, float]] = []
    for record in list(search_history or []):
        elapsed = record.get("elapsed_seconds")
        score = record.get("validation_score")
        if isinstance(elapsed, (int, float)) and isinstance(score, (int, float)):
            hist_points.append((float(elapsed), float(score)))

    if hist_points:
        hist_points.sort()
        plt = _import_plotting()
        fig, axis = plt.subplots(figsize=(7, 4.5))
        x_val, y_val = zip(*hist_points)
        axis.plot(x_val, y_val, marker="o", color="#2563eb", lw=1.8, label="Trial Evaluation")

        # Best-so-far step curve
        best_so_far: list[float] = []
        cur_best = -float("inf")
        for s in y_val:
            cur_best = max(cur_best, s)
            best_so_far.append(cur_best)
        axis.step(x_val, best_so_far, where="post", color="#16a34a", lw=2.2, label="Best-so-far Score")

        axis.set_xlabel("Elapsed Search Time (seconds)", fontsize=11)
        axis.set_ylabel("Validation Score (ROC-AUC)", fontsize=11)
        axis.set_title("Successive Halving Multi-Fidelity Search Trajectory", fontsize=12, fontweight="bold")
        axis.legend(loc="lower right", framealpha=0.9)
        axis.grid(True, linestyle="--", alpha=0.5)
        fig.tight_layout()
        p_traj = output / "validation_score_vs_search_time.png"
        fig.savefig(p_traj, dpi=160)
        plt.close(fig)
        saved.append(p_traj)

    return saved
