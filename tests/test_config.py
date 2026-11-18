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


def test_load_and_validate_multifidelity_yaml() -> None:
    config = load_config("configs/multifidelity.yaml")
    assert isinstance(config, dict)
    assert config["dataset"]["path"] == "bank/bank-full.csv"
    assert config["split"]["train_size"] == 0.64
    assert config["split"]["validation_size"] == 0.16
    assert config["split"]["test_size"] == 0.20
    assert "multifidelity" in config

    mf = config["multifidelity"]
    assert mf["time_budget_seconds"] == 60.0
    assert mf["n_initial_candidates"] == 12
    assert mf["growth_factor"] == 2.0
    assert mf["min_fidelity"] == 0.125
    assert mf["max_fidelity"] == 1.0
    assert mf["strategy"] == "knee_point"
    assert mf["constraints"]["min_roc_auc"] == 0.70
    assert config["results"]["save_plots"] is True


def test_validate_config_rejects_missing_optimization_sections() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="must include 'baseline' or 'multifidelity'"):
        validate_config(bad_config)


def test_validate_config_rejects_invalid_growth_factor() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "multifidelity": {"time_budget_seconds": 60, "growth_factor": 0.5},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="growth_factor must be strictly greater than 1.0"):
        validate_config(bad_config)


def test_validate_config_rejects_invalid_fidelity_range() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "multifidelity": {"time_budget_seconds": 60, "min_fidelity": 1.2, "max_fidelity": 1.0},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="Fidelities must satisfy"):
        validate_config(bad_config)


def test_validate_config_rejects_invalid_candidate_count() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "multifidelity": {"time_budget_seconds": 60, "n_initial_candidates": 0},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="n_initial_candidates must be an integer >= 1"):
        validate_config(bad_config)


def test_validate_config_rejects_invalid_selection_strategy() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "multifidelity": {"time_budget_seconds": 60, "strategy": "magic_selector"},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="strategy 'magic_selector' is invalid"):
        validate_config(bad_config)


def test_validate_config_rejects_invalid_constraint_threshold() -> None:
    bad_config = {
        "dataset": {"path": "dummy.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "multifidelity": {"time_budget_seconds": 60, "constraints": {"min_roc_auc": 1.5}},
        "results": {"root_dir": "results"},
    }
    with pytest.raises(ConfigurationError, match="min_roc_auc must be between 0.0 and 1.0"):
        validate_config(bad_config)


def test_multifidelity_cli_defaults_and_overrides() -> None:
    from scripts.run_multifidelity import build_parser

    parser = build_parser()

    # 1. Defaults verification
    default_args = parser.parse_args([])
    assert default_args.config == "configs/multifidelity.yaml"
    assert default_args.budget is None
    assert default_args.seed is None
    assert default_args.candidates is None
    assert default_args.growth_factor is None
    assert default_args.strategy is None
    assert default_args.min_roc_auc is None

    # 2. Command-line overrides verification
    custom_args = parser.parse_args([
        "--config", "configs/baseline.yaml",
        "--budget", "120.0",
        "--seed", "123",
        "--candidates", "16",
        "--growth-factor", "3.0",
        "--strategy", "best_quality",
        "--min-roc-auc", "0.75",
        "--estimators", "rf", "lrl2",
    ])
    assert custom_args.config == "configs/baseline.yaml"
    assert custom_args.budget == 120.0
    assert custom_args.seed == 123
    assert custom_args.candidates == 16
    assert custom_args.growth_factor == 3.0
    assert custom_args.strategy == "best_quality"
    assert custom_args.min_roc_auc == 0.75
    assert custom_args.estimators == ["rf", "lrl2"]


