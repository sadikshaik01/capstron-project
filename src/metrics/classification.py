"""Safe, JSON-friendly metrics for binary classification experiments.

The reference experiment uses ``"yes"`` as the positive Bank Marketing
outcome.  Callers working with encoded targets should pass
``positive_label=1`` explicitly.  ROC-AUC is intentionally reported as
``None`` when a valid calculation is impossible (for example, a one-class
evaluation split or unavailable probability scores); it is never substituted
with a made-up value.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Sequence

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def _to_builtin(value: Any) -> Any:
    """Convert common NumPy values into values accepted by ``json.dumps``."""

    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return [_to_builtin(item) for item in value.tolist()]
    if isinstance(value, (list, tuple)):
        return [_to_builtin(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _to_builtin(item) for key, item in value.items()}
    return value


def _as_1d_array(values: Any, *, name: str) -> np.ndarray:
    """Normalise a Series/list/array to a non-empty one-dimensional array."""

    if hasattr(values, "to_numpy"):
        values = values.to_numpy()
    elif not isinstance(values, (np.ndarray, list, tuple)) and isinstance(values, Iterable):
        values = list(values)

    array = np.asarray(values)
    if array.ndim == 0:
        raise ValueError(f"{name} must be a one-dimensional sequence, not a scalar.")
    array = array.reshape(-1)
    if array.size == 0:
        raise ValueError(f"{name} must not be empty.")
    return array


def _labels_equal(left: Any, right: Any) -> bool:
    """Equality helper that also behaves predictably for NumPy scalar labels."""

    try:
        result = left == right
        return bool(result) if not isinstance(result, np.ndarray) else bool(np.all(result))
    except (TypeError, ValueError):
        return False


def _unique_labels(values: Sequence[Any]) -> list[Any]:
    """Return deterministic unique labels while tolerating non-sortable types."""

    unique: list[Any] = []
    for value in values:
        if not any(_labels_equal(value, observed) for observed in unique):
            unique.append(value)
    try:
        return sorted(unique)
    except TypeError:
        # Mixed label types are unusual, but preserving observed order is safer
        # than crashing while constructing an otherwise useful confusion matrix.
        return unique


def _infer_positive_label(labels: Sequence[Any]) -> Any:
    """Infer a conventional positive class only when the caller did not supply one."""

    if not labels:
        raise ValueError("Cannot infer a positive label from an empty label set.")
    for candidate in labels:
        if _labels_equal(candidate, 1):
            return candidate
    for candidate in labels:
        if _labels_equal(candidate, True):
            return candidate
    # For ordinary binary strings, sorted labels make ``yes`` the positive class.
    return labels[-1]


def _contains_label(labels: Sequence[Any], candidate: Any) -> bool:
    return any(_labels_equal(candidate, label) for label in labels)


def _score_vector_for_positive_label(
    scores: Any,
    *,
    n_samples: int,
    positive_label: Any,
    observed_labels: Sequence[Any],
    score_labels: Sequence[Any] | None,
) -> np.ndarray | None:
    """Extract a binary positive-class score without guessing an unsafe column."""

    if hasattr(scores, "to_numpy"):
        scores = scores.to_numpy()
    score_array = np.asarray(scores, dtype=float)
    if score_array.ndim == 1:
        if score_array.shape[0] != n_samples:
            raise ValueError("y_score and y_true must contain the same number of samples.")
        return score_array
    if score_array.ndim != 2 or score_array.shape[0] != n_samples:
        raise ValueError(
            "y_score must be a one-dimensional score vector or a two-dimensional "
            "probability matrix aligned with y_true."
        )
    if score_array.shape[1] == 1:
        return score_array[:, 0]

    column_labels = list(score_labels) if score_labels is not None else list(observed_labels)
    if len(column_labels) != score_array.shape[1]:
        # A class/probability-column mismatch cannot be resolved safely.
        return None
    for index, label in enumerate(column_labels):
        if _labels_equal(label, positive_label):
            return score_array[:, index]
    return None


@dataclass(frozen=True)
class ClassificationMetricResult:
    """Classification scores plus enough metadata to interpret them safely."""

    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: float | None
    roc_auc_status: str
    confusion_matrix: list[list[int]]
    labels: list[Any]
    support: int
    average: str
    positive_label: Any
    pr_auc: float | None = None
    pr_auc_status: str = "not_provided"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation suitable for results JSON."""

        return {
            "accuracy": self.accuracy,
            "precision": self.precision,
            "recall": self.recall,
            "f1": self.f1,
            "roc_auc": self.roc_auc,
            "roc_auc_status": self.roc_auc_status,
            "pr_auc": self.pr_auc,
            "pr_auc_status": self.pr_auc_status,
            "confusion_matrix": self.confusion_matrix,
            "labels": _to_builtin(self.labels),
            "support": self.support,
            "average": self.average,
            "positive_label": _to_builtin(self.positive_label),
        }


# A concise compatibility name for callers that prefer plural metric nouns.
ClassificationMetrics = ClassificationMetricResult


def compute_classification_metrics(
    y_true: Any,
    y_pred: Any,
    y_score: Any | None = None,
    *,
    positive_label: Any = "yes",
    score_labels: Sequence[Any] | None = None,
    average: str | None = None,
    zero_division: int | str = 0,
) -> ClassificationMetricResult:
    """Compute core classification metrics without hiding invalid ROC-AUC cases.

    Args:
        y_true: Observed target values.
        y_pred: Predicted class labels, aligned with ``y_true``.
        y_score: Optional positive-class probabilities/scores, or a probability
            matrix.  For a matrix, pass ``score_labels=model.classes_`` whenever
            possible so that the positive column is unambiguous.
        positive_label: Positive class for binary precision, recall, F1 and
            ROC-AUC.  The Bank Marketing convention is ``"yes"``.  Encoded
            targets should explicitly use ``1``.
        score_labels: Labels corresponding to columns in a two-dimensional
            ``y_score`` matrix.
        average: sklearn averaging method.  If omitted, binary averaging is
            used for one/two-class predictions and macro averaging otherwise.
        zero_division: Passed to sklearn's precision/recall/F1 implementations.

    Returns:
        A :class:`ClassificationMetricResult`. ``roc_auc`` is ``None`` rather
        than a fabricated number if scores are unavailable, score columns cannot
        be aligned, or ``y_true`` has fewer than two classes.
    """

    true_values = _as_1d_array(y_true, name="y_true")
    predicted_values = _as_1d_array(y_pred, name="y_pred")
    if true_values.shape[0] != predicted_values.shape[0]:
        raise ValueError("y_true and y_pred must contain the same number of samples.")

    observed_labels = _unique_labels([*true_values.tolist(), *predicted_values.tolist()])
    if not observed_labels:
        raise ValueError("At least one observed class label is required.")

    resolved_positive_label = (
        _infer_positive_label(observed_labels)
        if positive_label is None
        else positive_label
    )
    resolved_average = average or ("binary" if len(observed_labels) <= 2 else "macro")
    if resolved_average == "binary" and not _contains_label(observed_labels, resolved_positive_label):
        raise ValueError(
            f"positive_label={resolved_positive_label!r} does not occur in y_true or y_pred. "
            "Pass the label used by the evaluated target (for encoded targets, usually 1)."
        )

    metric_kwargs: dict[str, Any] = {"zero_division": zero_division}
    if resolved_average == "binary":
        metric_kwargs["pos_label"] = resolved_positive_label
    else:
        metric_kwargs["average"] = resolved_average

    accuracy = float(accuracy_score(true_values, predicted_values))
    precision = float(precision_score(true_values, predicted_values, **metric_kwargs))
    recall = float(recall_score(true_values, predicted_values, **metric_kwargs))
    f1 = float(f1_score(true_values, predicted_values, **metric_kwargs))
    matrix = confusion_matrix(true_values, predicted_values, labels=observed_labels)

    roc_auc: float | None = None
    roc_auc_status = "not_provided"
    pr_auc: float | None = None
    pr_auc_status = "not_provided"
    true_labels = _unique_labels(true_values.tolist())
    if y_score is not None:
        if len(true_labels) < 2:
            roc_auc_status = "undefined_single_class_target"
            pr_auc_status = "undefined_single_class_target"
        elif len(true_labels) == 2:
            if not _contains_label(true_labels, resolved_positive_label):
                roc_auc_status = "undefined_positive_label_absent_from_target"
                pr_auc_status = "undefined_positive_label_absent_from_target"
            else:
                score_vector = _score_vector_for_positive_label(
                    y_score,
                    n_samples=true_values.shape[0],
                    positive_label=resolved_positive_label,
                    observed_labels=true_labels,
                    score_labels=score_labels,
                )
                if score_vector is None:
                    roc_auc_status = "undefined_unaligned_score_columns"
                    pr_auc_status = "undefined_unaligned_score_columns"
                else:
                    try:
                        binary_target = np.asarray(
                            [_labels_equal(value, resolved_positive_label) for value in true_values],
                            dtype=int,
                        )
                        roc_auc = float(roc_auc_score(binary_target, score_vector))
                        roc_auc_status = "computed"
                        try:
                            pr_auc = float(average_precision_score(binary_target, score_vector))
                            pr_auc_status = "computed"
                        except ValueError:
                            pr_auc_status = "undefined_invalid_scores"
                    except ValueError:
                        roc_auc_status = "undefined_invalid_scores"
        else:
            # Multi-class AUC requires a class-aligned probability matrix.  This
            # keeps the helper useful beyond the binary capstone task without
            # guessing score-column order.
            score_array = np.asarray(y_score, dtype=float)
            if (
                score_array.ndim == 2
                and score_labels is not None
                and len(score_labels) == score_array.shape[1]
            ):
                try:
                    roc_auc = float(
                        roc_auc_score(
                            true_values,
                            score_array,
                            labels=list(score_labels),
                            multi_class="ovr",
                            average="macro",
                        )
                    )
                    roc_auc_status = "computed"
                except ValueError:
                    roc_auc_status = "undefined_invalid_scores"
            else:
                roc_auc_status = "undefined_multiclass_scores_require_score_labels"

    return ClassificationMetricResult(
        accuracy=accuracy,
        precision=precision,
        recall=recall,
        f1=f1,
        roc_auc=roc_auc,
        roc_auc_status=roc_auc_status,
        pr_auc=pr_auc,
        pr_auc_status=pr_auc_status,
        confusion_matrix=[[int(value) for value in row] for row in matrix.tolist()],
        labels=[_to_builtin(label) for label in observed_labels],
        support=int(true_values.shape[0]),
        average=resolved_average,
        positive_label=_to_builtin(resolved_positive_label),
    )


def evaluate_classification(
    y_true: Any,
    y_pred: Any,
    y_score: Any | None = None,
    *,
    positive_label: Any = "yes",
    score_labels: Sequence[Any] | None = None,
    average: str | None = None,
    zero_division: int | str = 0,
) -> dict[str, Any]:
    """Return JSON-serializable reference-baseline classification metrics.

    This is the preferred experiment-runner API.  It always exposes exactly the
    core result keys ``accuracy``, ``precision``, ``recall``, ``f1``,
    ``roc_auc`` and ``confusion_matrix``.  ``roc_auc`` is ``None`` when invalid.
    """

    return compute_classification_metrics(
        y_true,
        y_pred,
        y_score,
        positive_label=positive_label,
        score_labels=score_labels,
        average=average,
        zero_division=zero_division,
    ).to_dict()


# Explicit aliases make this module easy to adopt from either notebook or runner
# code without duplicating implementation.
calculate_classification_metrics = evaluate_classification
classification_metrics = evaluate_classification

