"""Runnable, reproducible experiment entry points and artifact helpers."""

from .artifacts import (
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
from .baseline import parse_flaml_search_history, run_baseline_experiment
from .config import (
    ConfigurationError,
    collect_software_metadata,
    create_experiment_id,
    load_config,
    resolve_repo_path,
    validate_config,
)
from .telemetry import EnergyMeasurement, EnergyTracker, ResourceTelemetry, TelemetryTracker

__all__ = [
    "ConfigurationError",
    "EnergyMeasurement",
    "EnergyTracker",
    "ResourceTelemetry",
    "TelemetryTracker",
    "collect_software_metadata",
    "create_artifact_paths",
    "create_baseline_plots",
    "create_budget_comparison_plot",
    "create_calibration_plot",
    "create_confusion_matrix_plot",
    "create_experiment_id",
    "create_feature_importance_plot",
    "create_multifidelity_plots",
    "create_pareto_frontier_plot",
    "create_roc_curve_plot",
    "create_test_performance_plot",
    "load_config",
    "parse_flaml_search_history",
    "resolve_repo_path",
    "run_baseline_experiment",
    "save_model",
    "save_predictions",
    "to_jsonable",
    "validate_config",
    "write_json",
]
