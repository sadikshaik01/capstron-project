"""Configuration loading and reproducibility metadata for experiments."""

from __future__ import annotations

from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any, Mapping
import math
import platform
import re
import sys
import uuid

import yaml


class ConfigurationError(ValueError):
    """Raised when an experiment configuration is incomplete or unsafe."""


def load_config(path: str | Path) -> dict[str, Any]:
    """Load and validate a YAML configuration file."""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file does not exist: {config_path}")

    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)

    if not isinstance(config, dict):
        raise ConfigurationError("The YAML root must be a mapping.")
    validate_config(config)
    return config


def validate_config(config: Mapping[str, Any]) -> None:
    """Reject configurations that would produce an ambiguous or invalid run."""
    for section in ("dataset", "split", "baseline", "results"):
        if not isinstance(config.get(section), Mapping):
            raise ConfigurationError(f"Missing required '{section}' mapping.")

    dataset = config["dataset"]
    if not isinstance(dataset.get("path"), str) or not dataset["path"].strip():
        raise ConfigurationError("dataset.path must be a non-empty string.")
    if not isinstance(dataset.get("target_column"), str) or not dataset["target_column"]:
        raise ConfigurationError("dataset.target_column must be a non-empty string.")
    excluded = dataset.get("excluded_features", [])
    if not isinstance(excluded, list) or not all(isinstance(value, str) for value in excluded):
        raise ConfigurationError("dataset.excluded_features must be a list of column names.")

    split = config["split"]
    split_names = ("train_size", "validation_size", "test_size")
    try:
        ratios = [float(split[name]) for name in split_names]
    except (KeyError, TypeError, ValueError) as error:
        raise ConfigurationError(
            "split must include numeric train_size, validation_size, and test_size values."
        ) from error
    if any(ratio <= 0 or ratio >= 1 for ratio in ratios):
        raise ConfigurationError("Each split ratio must be strictly between 0 and 1.")
    if not math.isclose(sum(ratios), 1.0, abs_tol=1e-9):
        raise ConfigurationError("Split ratios must sum exactly to 1.0.")
    if not isinstance(split.get("seed"), int):
        raise ConfigurationError("split.seed must be an integer.")

    baseline = config["baseline"]
    try:
        time_budget = float(baseline["time_budget_seconds"])
    except (KeyError, TypeError, ValueError) as error:
        raise ConfigurationError("baseline.time_budget_seconds must be positive.") from error
    if time_budget <= 0:
        raise ConfigurationError("baseline.time_budget_seconds must be positive.")
    estimators = baseline.get("estimator_list")
    if not isinstance(estimators, list) or not estimators or not all(
        isinstance(estimator, str) and estimator for estimator in estimators
    ):
        raise ConfigurationError("baseline.estimator_list must be a non-empty list of names.")

    results = config["results"]
    if not isinstance(results.get("root_dir"), str) or not results["root_dir"].strip():
        raise ConfigurationError("results.root_dir must be a non-empty string.")


def resolve_repo_path(path_value: str | Path, repo_root: str | Path) -> Path:
    """Resolve a config path relative to the repository unless it is absolute."""
    candidate = Path(path_value)
    return candidate if candidate.is_absolute() else Path(repo_root) / candidate


def create_experiment_id(config: Mapping[str, Any], now: datetime | None = None) -> str:
    """Create a filesystem-safe identifier without implying any model result."""
    project = config.get("project", {})
    prefix = str(project.get("experiment_prefix", "experiment"))
    safe_prefix = re.sub(r"[^A-Za-z0-9_-]+", "-", prefix).strip("-") or "experiment"
    timestamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    return f"{safe_prefix}_{timestamp}_{uuid.uuid4().hex[:8]}"


def collect_software_metadata() -> dict[str, Any]:
    """Return runtime metadata needed to reproduce a completed experiment."""
    packages = {
        "pandas": "pandas",
        "numpy": "numpy",
        "scikit_learn": "scikit-learn",
        "flaml": "FLAML",
        "matplotlib": "matplotlib",
        "psutil": "psutil",
        "pyyaml": "PyYAML",
        "joblib": "joblib",
    }
    versions: dict[str, str | None] = {}
    for key, distribution in packages.items():
        try:
            versions[key] = metadata.version(distribution)
        except metadata.PackageNotFoundError:
            versions[key] = None

    return {
        "python_version": sys.version,
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "package_versions": versions,
    }
