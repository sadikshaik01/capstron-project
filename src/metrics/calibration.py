"""Calibration metrics for binary probability predictions.

Expected Calibration Error (ECE) is calculated as::

    ECE = sum_b (n_b / n) * |accuracy(b) - confidence(b)|

where ``confidence(b)`` is the mean predicted positive probability in bin
``b`` and ``accuracy(b)`` is the observed positive-event frequency.  The
implementation uses fixed-width bins over ``[0, 1]`` and returns the bin-level
details needed for an honest calibration plot.  ECE is descriptive, not a
validated claim of calibration quality on its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from .classification import _as_1d_array, _contains_label, _infer_positive_label, _to_builtin, _unique_labels


@dataclass(frozen=True)
class CalibrationBin:
    """One fixed-width probability bin used in an ECE calculation."""

    index: int
    lower_bound: float
    upper_bound: float
    count: int
    mean_predicted_probability: float | None
    observed_frequency: float | None
    absolute_gap: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "count": self.count,
            "mean_predicted_probability": self.mean_predicted_probability,
            "observed_frequency": self.observed_frequency,
            "absolute_gap": self.absolute_gap,
        }


@dataclass(frozen=True)
class CalibrationResult:
    """Serializable ECE result and bin-level supporting measurements."""

    expected_calibration_error: float
    n_bins: int
    positive_label: Any
    bins: tuple[CalibrationBin, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "expected_calibration_error": self.expected_calibration_error,
            "n_bins": self.n_bins,
            "positive_label": _to_builtin(self.positive_label),
            "bins": [bin_result.to_dict() for bin_result in self.bins],
            "binning": "uniform_width_over_[0,1]",
        }


def _probability_vector(
    probabilities: Any,
    *,
    n_samples: int,
    positive_label: Any,
    score_labels: Sequence[Any] | None,
    observed_labels: Sequence[Any],
) -> np.ndarray:
    """Validate and extract a positive-event probability vector."""

    if hasattr(probabilities, "to_numpy"):
        probabilities = probabilities.to_numpy()
    values = np.asarray(probabilities, dtype=float)
    if values.ndim == 1:
        result = values
    elif values.ndim == 2 and values.shape[1] == 1:
        result = values[:, 0]
    elif values.ndim == 2:
        columns = list(score_labels) if score_labels is not None else list(observed_labels)
        if len(columns) != values.shape[1]:
            raise ValueError(
                "For a multi-column probability matrix, pass score_labels aligned "
                "with its columns (for example estimator.classes_)."
            )
        matching_indices = [
            index for index, label in enumerate(columns) if label == positive_label
        ]
        if not matching_indices:
            raise ValueError("positive_label is absent from the probability-matrix columns.")
        result = values[:, matching_indices[0]]
    else:
        raise ValueError("probabilities must be a one-dimensional vector or two-dimensional matrix.")

    if result.shape[0] != n_samples:
        raise ValueError("y_true and probabilities must contain the same number of samples.")
    if not np.all(np.isfinite(result)):
        raise ValueError("probabilities must contain finite values only.")
    if np.any(result < 0.0) or np.any(result > 1.0):
        raise ValueError("probabilities must lie in the closed interval [0, 1].")
    return result


def compute_expected_calibration_error(
    y_true: Any,
    probabilities: Any,
    *,
    n_bins: int = 10,
    positive_label: Any = "yes",
    score_labels: Sequence[Any] | None = None,
) -> CalibrationResult:
    """Calculate fixed-bin binary ECE and return its transparent components.

    Empty bins are retained in the returned result with ``None`` measurements;
    they contribute zero to ECE.  The function does not clip invalid
    probabilities, because silently changing experimental predictions would
    obscure a pipeline problem.
    """

    if not isinstance(n_bins, int) or isinstance(n_bins, bool) or n_bins < 1:
        raise ValueError("n_bins must be a positive integer.")

    target = _as_1d_array(y_true, name="y_true")
    observed_labels = _unique_labels(target.tolist())
    resolved_positive_label = (
        _infer_positive_label(observed_labels)
        if positive_label is None
        else positive_label
    )
    if not _contains_label(observed_labels, resolved_positive_label):
        raise ValueError(
            f"positive_label={resolved_positive_label!r} does not occur in y_true."
        )

    probability_vector = _probability_vector(
        probabilities,
        n_samples=target.shape[0],
        positive_label=resolved_positive_label,
        score_labels=score_labels,
        observed_labels=observed_labels,
    )
    binary_target = np.asarray(
        [value == resolved_positive_label for value in target], dtype=float
    )
    # ``1.0`` belongs in the final bin rather than creating an out-of-range bin.
    bin_indices = np.minimum((probability_vector * n_bins).astype(int), n_bins - 1)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bins: list[CalibrationBin] = []
    ece = 0.0
    sample_count = target.shape[0]

    for index in range(n_bins):
        in_bin = bin_indices == index
        count = int(np.sum(in_bin))
        if count == 0:
            bins.append(
                CalibrationBin(
                    index=index,
                    lower_bound=float(edges[index]),
                    upper_bound=float(edges[index + 1]),
                    count=0,
                    mean_predicted_probability=None,
                    observed_frequency=None,
                    absolute_gap=None,
                )
            )
            continue

        confidence = float(np.mean(probability_vector[in_bin]))
        observed_frequency = float(np.mean(binary_target[in_bin]))
        gap = abs(observed_frequency - confidence)
        ece += (count / sample_count) * gap
        bins.append(
            CalibrationBin(
                index=index,
                lower_bound=float(edges[index]),
                upper_bound=float(edges[index + 1]),
                count=count,
                mean_predicted_probability=confidence,
                observed_frequency=observed_frequency,
                absolute_gap=float(gap),
            )
        )

    return CalibrationResult(
        expected_calibration_error=float(ece),
        n_bins=n_bins,
        positive_label=_to_builtin(resolved_positive_label),
        bins=tuple(bins),
    )


def expected_calibration_error(
    y_true: Any,
    probabilities: Any,
    *,
    n_bins: int = 10,
    positive_label: Any = "yes",
    score_labels: Sequence[Any] | None = None,
) -> float:
    """Return only the ECE scalar; use ``compute_...`` for bin diagnostics."""

    return compute_expected_calibration_error(
        y_true,
        probabilities,
        n_bins=n_bins,
        positive_label=positive_label,
        score_labels=score_labels,
    ).expected_calibration_error


calculate_expected_calibration_error = expected_calibration_error

