"""Unit tests for configuration loading, validation, and software metadata."""

from __future__ import annotations

import pytest

from src.experiments.config import (
    ConfigurationError,
    collect_software_metadata,
    create_experiment_id,
    load_config,
    validate_config,
)


def test_load_and_validate_baseline_yaml() -> None:
    config = load_config("configs/baseline.yaml")
    assert isinstance(config, dict)
    assert config["dataset"]["path"] == "bank/bank-full.csv"
    assert config["split"]["train_size"] == 0.64
    assert config["split"]["validation_size"] == 0.16
    assert config["split"]["test_size"] == 0.20
    assert config["baseline"]["time_budget_seconds"] == 60


def test_validate_config_rejects_invalid_split_sum() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.5, "validation_size": 0.2, "test_size": 0.2, "seed": 42},
        "baseline": {"time_budget_seconds": 60, "estimator_list": ["rf"]},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="sum exactly to 1.0"):
        validate_config(bad_config)


def test_validate_config_rejects_non_positive_budget() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "baseline": {"time_budget_seconds": 0, "estimator_list": ["rf"]},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="positive"):
        validate_config(bad_config)


def test_create_experiment_id_and_software_metadata() -> None:
    config = {"project": {"experiment_prefix": "test_o2"}}
    exp_id = create_experiment_id(config)
    assert exp_id.startswith("test_o2_")

    meta = collect_software_metadata()
    assert "python_version" in meta
    assert "package_versions" in meta
    assert "pandas" in meta["package_versions"]
    assert "scikit_learn" in meta["package_versions"]
