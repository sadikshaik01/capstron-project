"""Explainability module for model predictions, selection decisions, and decision thresholds.

Provides Review-3 / O4 explainability components:
1. Model-level explanations: Permutation feature importance on validation data.
2. Selection-level explanations: Transparent rationale for candidate selection,
   trade-off analysis, Pareto-front position, and rejection reasons for competing models.
3. Decision threshold optimization: Data-driven decision threshold selection on
   validation probabilities to resolve low recall on imbalanced data without test leakage.
"""

from __future__ import annotations

import logging
from typing import Any, Mapping, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score

from src.optimization.pareto import ParetoSelectionResult

logger = logging.getLogger("experiments.explainability")


def compute_local_feature_ablation(
    model: Any,
    X: Any,
    feature_names: Sequence[str],
    *,
    row_index: int = 0,
    positive_label: Any = "yes",
    top_n: int = 10,
) -> dict[str, Any]:
    """Explain one prediction by zeroing each transformed feature in turn.

    This dependency-free local explanation is intentionally labelled as an
    ablation sensitivity, not SHAP and not causal attribution.  It works for
    the estimators already supported by the project and returns a truthful
    unavailable status for estimators without probability predictions.
    """
    if not hasattr(model, "predict_proba") or not hasattr(model, "classes_"):
        return {
            "status": "unavailable",
            "method": "feature_ablation",
            "reason": "Selected estimator does not expose predict_proba/classes_.",
        }
    matrix = X.toarray() if hasattr(X, "toarray") else np.asarray(X)
    if matrix.ndim != 2 or not 0 <= row_index < matrix.shape[0]:
        raise ValueError("row_index must identify a row in a two-dimensional feature matrix.")
    classes = list(model.classes_)
    if positive_label not in classes:
        positive_label = classes[-1]
    positive_index = classes.index(positive_label)
    baseline = matrix[row_index : row_index + 1].copy()
    baseline_probability = float(model.predict_proba(baseline)[0, positive_index])
    names = list(feature_names)
    if len(names) != baseline.shape[1]:
        names = [f"feature_{index}" for index in range(baseline.shape[1])]

    changes: list[dict[str, Any]] = []
    for index, feature_name in enumerate(names):
        ablated = baseline.copy()
        ablated[0, index] = 0.0
        ablated_probability = float(model.predict_proba(ablated)[0, positive_index])
        changes.append(
            {
                "feature": feature_name,
                "feature_value": float(baseline[0, index]),
                "probability_change_when_ablated": round(baseline_probability - ablated_probability, 6),
            }
        )
    changes.sort(key=lambda item: (-abs(item["probability_change_when_ablated"]), item["feature"]))
    return {
        "status": "computed",
        "method": "single_feature_zero_ablation",
        "row_index": row_index,
        "positive_label": positive_label,
        "predicted_positive_probability": round(baseline_probability, 6),
        "top_feature_sensitivities": changes[:top_n],
        "limitations": [
            "This is a local perturbation sensitivity on encoded features, not a causal explanation.",
            "Zeroing an encoded feature can be an unrealistic counterfactual for some source features.",
        ],
    }


def compute_permutation_feature_importance(
    model: Any,
    X_val: Any,
    y_val: Any,
    feature_names: Sequence[str],
    *,
    scoring: str = "roc_auc",
    n_repeats: int = 5,
    random_state: int = 42,
    top_n: int = 15,
    n_jobs: int = 1,
) -> dict[str, Any]:
    """Calculate model-agnostic permutation feature importances on validation split."""
    if hasattr(X_val, "to_numpy"):
        X_mat = X_val.to_numpy()
    else:
        X_mat = np.asarray(X_val)

    # Encode labels if required by sklearn scorer
    if "yes" in y_val or "no" in y_val:
        y_binary = np.asarray([1 if val == "yes" else 0 for val in y_val])
    else:
        y_binary = np.asarray(y_val)

    try:
        perm_res = permutation_importance(
            model,
            X_mat,
            y_binary,
            scoring=scoring,
            n_repeats=n_repeats,
            random_state=random_state,
            n_jobs=n_jobs,
        )

        importances_mean = perm_res.importances_mean
        importances_std = perm_res.importances_std

        # Pair with feature names
        names = list(feature_names) if len(feature_names) == X_mat.shape[1] else [f"feature_{i}" for i in range(X_mat.shape[1])]
        pairs = []
        for name, mean_imp, std_imp in zip(names, importances_mean, importances_std):
            pairs.append(
                {
                    "feature": name,
                    "importance_mean": round(float(mean_imp), 5),
                    "importance_std": round(float(std_imp), 5),
                }
            )

        # Sort descending by importance_mean
        pairs.sort(key=lambda p: p["importance_mean"], reverse=True)
        top_pairs = pairs[:top_n]

        return {
            "scoring": scoring,
            "n_repeats": n_repeats,
            "top_features": top_pairs,
            "all_features_count": len(pairs),
        }
    except Exception as exc:
        logger.warning("Permutation importance calculation failed: %s", exc)
        return {
            "scoring": scoring,
            "error": str(exc),
            "top_features": [],
        }


def optimize_decision_threshold(
    y_true: Any,
    y_probs: Any,
    *,
    metric: str = "f1",
    positive_label: Any = "yes",
    n_thresholds: int = 100,
) -> dict[str, Any]:
    """Find the optimal decision threshold on validation data to maximize recall/F1."""
    if hasattr(y_true, "values"):
        y_arr = y_true.values
    else:
        y_arr = np.asarray(y_true)

    binary_true = np.asarray([1 if val == positive_label else 0 for val in y_arr])
    probs = np.asarray(y_probs, dtype=float)

    thresholds = np.linspace(0.05, 0.95, n_thresholds)
    best_thresh = 0.5
    best_score = -float("inf")
    metrics_at_best = {}

    for thresh in thresholds:
        preds = (probs >= thresh).astype(int)
        if metric == "f1":
            score = float(f1_score(binary_true, preds, zero_division=0))
        elif metric == "recall":
            score = float(recall_score(binary_true, preds, zero_division=0))
        elif metric == "balanced":
            prec = precision_score(binary_true, preds, zero_division=0)
            rec = recall_score(binary_true, preds, zero_division=0)
            score = float((prec + rec) / 2.0)
        else:
            score = float(f1_score(binary_true, preds, zero_division=0))

        if score > best_score:
            best_score = score
            best_thresh = thresh
            metrics_at_best = {
                "threshold": round(float(thresh), 4),
                "f1": round(float(f1_score(binary_true, preds, zero_division=0)), 4),
                "precision": round(float(precision_score(binary_true, preds, zero_division=0)), 4),
                "recall": round(float(recall_score(binary_true, preds, zero_division=0)), 4),
            }

    # Compare default 0.5 vs optimal threshold
    default_preds = (probs >= 0.5).astype(int)
    metrics_at_default = {
        "threshold": 0.5,
        "f1": round(float(f1_score(binary_true, default_preds, zero_division=0)), 4),
        "precision": round(float(precision_score(binary_true, default_preds, zero_division=0)), 4),
        "recall": round(float(recall_score(binary_true, default_preds, zero_division=0)), 4),
    }

    return {
        "optimization_metric": metric,
        "optimal_threshold": round(float(best_thresh), 4),
        "validation_metrics_at_optimal": metrics_at_best,
        "validation_metrics_at_default_0_5": metrics_at_default,
        "recall_improvement": round(metrics_at_best["recall"] - metrics_at_default["recall"], 4),
    }


def generate_explainable_selection_report(
    pareto_result: ParetoSelectionResult,
    feature_importance_report: dict[str, Any],
    threshold_report: Optional[dict[str, Any]] = None,
    local_explanation: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Generate comprehensive human- and machine-readable explainability report."""
    selected = pareto_result.selected_candidate
    if not selected:
        return {
            "status": "infeasible",
            "message": "No model was selected because all candidates were infeasible.",
            "rejections": pareto_result.feasibility_audit,
        }

    competing_rejections = []
    for cand_id, audit in pareto_result.feasibility_audit.items():
        if cand_id != selected.candidate_id:
            competing_rejections.append(
                {
                    "candidate_id": cand_id,
                    "reason": audit.get("rejection_reason", "Not selected"),
                    "is_feasible": audit.get("is_feasible", False),
                }
            )

    report = {
        "selected_model": {
            "candidate_id": selected.candidate_id,
            "family": selected.estimator_name,
            "hyperparameters": selected.hyperparameters,
            "quality_scores": selected.quality_scores,
            "cost_measurements": selected.cost_measurements,
            "energy_proxy_joules": selected.energy_proxy_joules,
            "carbon_proxy_grams": selected.carbon_proxy_grams,
        },
        "selection_strategy": pareto_result.selection_strategy,
        "selection_rationale": pareto_result.selection_rationale,
        "pareto_frontier_count": len(pareto_result.pareto_frontier),
        "competing_candidates_rejected_count": len(competing_rejections),
        "competing_candidates_audit": competing_rejections[:10],
        "feature_importance": feature_importance_report,
        "local_prediction_explanation": local_explanation,
        "decision_threshold_analysis": threshold_report,
    }
    return report
