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
    for section in ("dataset", "split", "results"):
        if not isinstance(config.get(section), Mapping):
            raise ConfigurationError(f"Missing required '{section}' mapping.")

    # At least one experiment runner section must be present
    has_baseline = isinstance(config.get("baseline"), Mapping)
    has_multifidelity = isinstance(config.get("multifidelity"), Mapping)
    if not has_baseline and not has_multifidelity:
        raise ConfigurationError("Missing required optimization mapping: configuration must include 'baseline' or 'multifidelity'.")

    dataset = config["dataset"]
    if not isinstance(dataset.get("path"), str) or not dataset["path"].strip():
        raise ConfigurationError("dataset.path must be a non-empty string.")
    if not isinstance(dataset.get("target_column"), str) or not dataset["target_column"]:
        raise ConfigurationError("dataset.target_column must be a non-empty string.")
    adapter = dataset.get("adapter", "bank_marketing")
    if adapter not in {"bank_marketing", "generic"}:
        raise ConfigurationError("dataset.adapter must be 'bank_marketing' or 'generic'.")
    if "metadata" in dataset and not isinstance(dataset["metadata"], Mapping):
        raise ConfigurationError("dataset.metadata must be a mapping when supplied.")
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

    if has_baseline:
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

    if has_multifidelity:
        mf = config["multifidelity"]
        try:
            time_budget = float(mf.get("time_budget_seconds", 60.0))
        except (TypeError, ValueError) as error:
            raise ConfigurationError("multifidelity.time_budget_seconds must be a positive number.") from error
        if time_budget <= 0:
            raise ConfigurationError("multifidelity.time_budget_seconds must be positive.")

        if "n_initial_candidates" in mf:
            n_cands = mf["n_initial_candidates"]
            if not isinstance(n_cands, int) or n_cands < 1:
                raise ConfigurationError("multifidelity.n_initial_candidates must be an integer >= 1.")

        if "growth_factor" in mf:
            try:
                growth = float(mf["growth_factor"])
            except (TypeError, ValueError) as error:
                raise ConfigurationError("multifidelity.growth_factor must be a number > 1.0.") from error
            if growth <= 1.0:
                raise ConfigurationError("multifidelity.growth_factor must be strictly greater than 1.0.")

        min_fid = float(mf.get("min_fidelity", 0.125))
        max_fid = float(mf.get("max_fidelity", 1.0))
        if min_fid <= 0.0 or min_fid > max_fid or max_fid > 1.0:
            raise ConfigurationError(
                f"Fidelities must satisfy 0 < min_fidelity ({min_fid}) <= max_fidelity ({max_fid}) <= 1.0."
            )

        strategy = mf.get("strategy", mf.get("selection_strategy"))
        if strategy is not None:
            valid_strategies = {"knee_point", "best_quality", "lowest_cost"}
            if strategy not in valid_strategies:
                raise ConfigurationError(
                    f"multifidelity.strategy '{strategy}' is invalid. Allowed choices: {sorted(valid_strategies)}."
                )

        if "estimator_list" in mf:
            mf_estimators = mf["estimator_list"]
            if not isinstance(mf_estimators, list) or not mf_estimators or not all(
                isinstance(e, str) and e for e in mf_estimators
            ):
                raise ConfigurationError("multifidelity.estimator_list must be a non-empty list of names.")

        if "constraints" in mf:
            constraints = mf["constraints"]
            if not isinstance(constraints, Mapping):
                raise ConfigurationError("multifidelity.constraints must be a mapping of constraint criteria.")
            if "min_roc_auc" in constraints:
                roc_c = float(constraints["min_roc_auc"])
                if roc_c < 0.0 or roc_c > 1.0:
                    raise ConfigurationError("multifidelity.constraints.min_roc_auc must be between 0.0 and 1.0.")
            if "max_ece" in constraints:
                ece = float(constraints["max_ece"])
                if ece < 0.0 or ece > 1.0:
                    raise ConfigurationError("multifidelity.constraints.max_ece must be between 0.0 and 1.0.")

        if "n_jobs" in mf and (not isinstance(mf["n_jobs"], int) or mf["n_jobs"] == 0):
            raise ConfigurationError("multifidelity.n_jobs must be a non-zero integer.")
        if "early_stopping" in mf and not isinstance(mf["early_stopping"], bool):
            raise ConfigurationError("multifidelity.early_stopping must be a boolean.")

    results = config["results"]
    if not isinstance(results.get("root_dir"), str) or not results["root_dir"].strip():
        raise ConfigurationError("results.root_dir must be a non-empty string.")
    if "save_plots" in results and not isinstance(results["save_plots"], bool):
        raise ConfigurationError("results.save_plots must be a boolean.")

    evaluation = config.get("evaluation", {"mode": "exploratory"})
    if not isinstance(evaluation, Mapping):
        raise ConfigurationError("evaluation must be a mapping when supplied.")
    mode = evaluation.get("mode", "exploratory")
    if mode not in {"development", "exploratory", "acceptance"}:
        raise ConfigurationError("evaluation.mode must be development, exploratory, or acceptance.")
    if mode == "acceptance":
        if not isinstance(evaluation.get("acceptance_partition_id"), str) or not evaluation["acceptance_partition_id"].strip():
            raise ConfigurationError("acceptance evaluation requires evaluation.acceptance_partition_id.")
        if not isinstance(evaluation.get("acceptance_lock_path"), str) or not evaluation["acceptance_lock_path"].strip():
            raise ConfigurationError("acceptance evaluation requires evaluation.acceptance_lock_path.")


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
