"""End-to-end unit and integration tests for the O2 reference AutoML baseline."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from src.experiments.baseline import run_baseline_experiment


@pytest.fixture
def sample_bank_marketing_dataset(tmp_path: Path) -> Path:
    """Create a valid semicolon-separated sample dataset satisfying the schema."""
    n_samples = 150
    # 88% no, 12% yes
    n_yes = int(n_samples * 0.20)
    n_no = n_samples - n_yes
    labels = ["no"] * n_no + ["yes"] * n_yes
    np.random.seed(42)
    np.random.shuffle(labels)

    df = pd.DataFrame(
        {
            "age": np.random.randint(20, 70, size=n_samples),
            "job": np.random.choice(["admin.", "services", "blue-collar", "technician"], size=n_samples),
            "marital": np.random.choice(["married", "single", "divorced"], size=n_samples),
            "education": np.random.choice(["primary", "secondary", "tertiary", "unknown"], size=n_samples),
            "default": np.random.choice(["no", "yes"], size=n_samples),
            "balance": np.random.randint(-500, 5000, size=n_samples),
            "housing": np.random.choice(["no", "yes"], size=n_samples),
            "loan": np.random.choice(["no", "yes"], size=n_samples),
            "contact": np.random.choice(["cellular", "telephone", "unknown"], size=n_samples),
            "day": np.random.randint(1, 31, size=n_samples),
            "month": np.random.choice(["may", "jun", "jul", "aug", "nov"], size=n_samples),
            "duration": np.random.randint(10, 800, size=n_samples),
            "campaign": np.random.randint(1, 10, size=n_samples),
            "pdays": np.random.choice([-1, 99, 180], size=n_samples),
            "previous": np.random.randint(0, 5, size=n_samples),
            "poutcome": np.random.choice(["unknown", "failure", "success", "other"], size=n_samples),
            "y": labels,
        }
    )
    dataset_path = tmp_path / "sample_bank.csv"
    df.to_csv(dataset_path, sep=";", index=False)
    return dataset_path


def test_run_baseline_experiment_end_to_end(sample_bank_marketing_dataset: Path, tmp_path: Path) -> None:
    results_dir = tmp_path / "results"
    config = {
        "project": {
            "name": "test-project",
            "experiment_prefix": "test_o2",
        },
        "dataset": {
            "path": str(sample_bank_marketing_dataset),
            "delimiter": ";",
            "target_column": "y",
            "excluded_features": ["duration"],
        },
        "split": {
            "train_size": 0.64,
            "validation_size": 0.16,
            "test_size": 0.20,
            "stratify": True,
            "seed": 42,
        },
        "baseline": {
            "time_budget_seconds": 2,
            "metric": "roc_auc",
            "estimator_list": ["lrl1", "rf"],
            "n_jobs": 1,
        },
        "results": {
            "root_dir": str(results_dir),
            "save_plots": True,
        },
    }

    result = run_baseline_experiment(
        config_input=config,
        repo_root=tmp_path,
        budget_seconds=2,
        seed=42,
        verbose=0,
    )

    # Verify return dictionary
    assert "experiment_id" in result
    assert "summary" in result
    assert "metrics" in result
    assert "paths" in result

    summary = result["summary"]
    assert summary["dataset"] == "bank-marketing"
    assert summary["budget"] == 2.0
    assert summary["test_accuracy"] is not None
    assert summary["runtime"] > 0
    assert summary["number_of_trials"] >= 1
    assert summary["energy_proxy_joules"] is not None
    assert summary["energy_proxy_per_candidate_joules"] is not None
    assert result["metrics"]["energy_accounting"]["method"] == "tdp_cpu_proxy_model"
    assert result["manifest"]["evidence"]["classification"] == "historical_exploratory"
    assert result["manifest"]["split_manifest"]["split_manifest_sha256"]

    # Verify generated artifact files
    paths = result["paths"]
    assert Path(paths["metrics"]).exists()
    assert Path(paths["manifest"]).exists()
    assert Path(paths["model"]).exists()
    assert Path(paths["predictions"]).exists()
    assert Path(paths["search_history"]).exists()

    # Check summary aggregate CSV and JSON
    summary_csv = results_dir / "experiments_summary.csv"
    summary_json = results_dir / "experiments_summary.json"
    assert summary_csv.exists()
    assert summary_json.exists()

    csv_df = pd.read_csv(summary_csv)
    assert len(csv_df) == 1
    assert csv_df.iloc[0]["experiment_id"] == result["experiment_id"]
