"""Tests for SQLite database persistence layer."""

import os
from pathlib import Path
import tempfile
import pytest

from src.db.database import (
    get_all_experiments,
    get_candidates_for_experiment,
    get_experiment_by_id,
    get_overview_statistics,
    init_db,
    record_acceptance_test,
    record_candidates,
    record_experiment,
    record_prediction,
    sync_experiments_from_disk,
)


@pytest.fixture
def temp_db(tmp_path):
    db_file = tmp_path / "test_experiments.db"
    init_db(db_file)
    return db_file


def test_init_and_record_experiment(temp_db):
    exp_payload = {
        "experiment_id": "test_exp_001",
        "task": "binary_classification",
        "dataset": "bank-marketing",
        "seed": 42,
        "budget": 60.0,
        "runtime": 15.5,
        "model": "rf",
        "hyperparameters": {"n_estimators": 50},
        "validation_score": 0.801,
        "test_roc_auc": 0.798,
        "test_f1": 0.34,
        "test_f1_optimal_thresh": 0.48,
    }
    record_experiment(exp_payload, db_path=temp_db)

    retrieved = get_experiment_by_id("test_exp_001", db_path=temp_db)
    assert retrieved is not None
    assert retrieved["experiment_id"] == "test_exp_001"
    assert retrieved["test_roc_auc"] == 0.798

    all_exps = get_all_experiments(db_path=temp_db)
    assert len(all_exps) == 1


def test_record_prediction_audit(temp_db):
    payload = {"age": 42, "job": "management"}
    pred_id = record_prediction(
        customer_payload=payload,
        predicted_probability=0.084,
        decision_default_th="no",
        decision_optimal_th="no",
        optimal_threshold=0.2591,
        latency_ms=12.5,
        model_id="test_model",
        db_path=temp_db,
    )
    assert pred_id > 0

    stats = get_overview_statistics(db_path=temp_db)
    assert stats["total_predictions_served"] >= 1


def test_overview_has_no_fabricated_metrics_when_database_is_empty(temp_db):
    stats = get_overview_statistics(temp_db)
    assert stats["total_experiments"] == 0
    assert stats["best_roc_auc"] is None
    assert stats["best_f1_score"] is None
    assert stats["avg_runtime_seconds"] is None
    assert stats["system_status"] == "NO_EXPERIMENT_DATA"


def test_duplicate_experiment_id_does_not_overwrite_existing_audit_row(temp_db):
    original = {
        "experiment_id": "immutable_exp", "task": "o2", "budget": 60.0, "runtime": 10.0,
        "seed": 42, "model": "rf", "test_roc_auc": 0.80,
    }
    changed = {**original, "runtime": 999.0, "test_roc_auc": 0.01}
    record_experiment(original, db_path=temp_db)
    record_experiment(changed, db_path=temp_db)
    stored = get_experiment_by_id("immutable_exp", db_path=temp_db)
    assert stored["runtime"] == 10.0
    assert stored["test_roc_auc"] == 0.80


def test_sync_experiments_from_disk(temp_db):
    summary_path = Path("results/experiments_summary.json")
    if summary_path.exists():
        count = sync_experiments_from_disk(summary_path=summary_path, db_path=temp_db)
        assert count > 0
        all_exps = get_all_experiments(db_path=temp_db)
        assert len(all_exps) == count


def test_record_and_query_candidates(temp_db):
    record_experiment({"experiment_id": "exp_cand_1", "task": "o3", "budget": 60.0, "runtime": 10.0, "seed": 42}, db_path=temp_db)
    inserted = record_candidates(
        "exp_cand_1",
        [
            {"candidate_id": "c1", "estimator_name": "rf", "rung": 1, "fidelity": 0.125, "quality_score": 0.78, "status": "PROMOTED"},
            {"candidate_id": "c2", "estimator_name": "lrl2", "rung": 1, "fidelity": 0.125, "quality_score": 0.71, "status": "STOPPED_EARLY"},
        ],
        db_path=temp_db,
    )
    assert inserted == 2
    rows = get_candidates_for_experiment("exp_cand_1", db_path=temp_db)
    assert len(rows) == 2
    assert rows[0]["candidate_id"] == "c1"
    assert rows[1]["eliminated"] == 1
