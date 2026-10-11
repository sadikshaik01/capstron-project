"""Metrics used by the reproducible O2 reference-baseline experiment."""

from .calibration import (
    CalibrationBin,
    CalibrationResult,
    calculate_expected_calibration_error,
    compute_expected_calibration_error,
    expected_calibration_error,
)
from .classification import (
    ClassificationMetricResult,
    ClassificationMetrics,
    calculate_classification_metrics,
    classification_metrics,
    compute_classification_metrics,
    evaluate_classification,
)
from .regret import (
    QualityUnderBudgetResult,
    SearchPoint,
    SearchRegretPoint,
    SearchRegretResult,
    TimeToTargetResult,
    calculate_search_regret,
    normalise_search_history,
    quality_under_budget,
    search_regret,
    time_to_target,
)
from .stability import (
    SelectionStabilityResult,
    SetSelectionStabilityResult,
    calculate_selection_stability,
    selection_stability,
    set_selection_stability,
)

__all__ = [
    "CalibrationBin",
    "CalibrationResult",
    "ClassificationMetricResult",
    "ClassificationMetrics",
    "QualityUnderBudgetResult",
    "SearchPoint",
    "SearchRegretPoint",
    "SearchRegretResult",
    "SelectionStabilityResult",
    "SetSelectionStabilityResult",
    "TimeToTargetResult",
    "calculate_classification_metrics",
    "calculate_expected_calibration_error",
    "calculate_search_regret",
    "calculate_selection_stability",
    "classification_metrics",
    "compute_classification_metrics",
    "compute_expected_calibration_error",
    "evaluate_classification",
    "expected_calibration_error",
    "normalise_search_history",
    "quality_under_budget",
    "search_regret",
    "selection_stability",
    "set_selection_stability",
    "time_to_target",
]
