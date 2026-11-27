"""Tests for immutable split evidence and acceptance-partition locks."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from src.data.registry import build_split_manifest
from src.experiments.config import ConfigurationError, validate_config
from src.experiments.evidence import AcceptanceLockError, resolve_evaluation_evidence


def _split_manifest() -> dict[str, object]:
    return build_split_manifest(
        dataset_sha256="dataset-fixture",
        target_column="y",
        train_indices=pd.Index([1, 2, 3, 4]),
        validation_indices=pd.Index([5, 6]),
        test_indices=pd.Index([7, 8]),
        train_size=0.5,
        validation_size=0.25,
        test_size=0.25,
        seed=42,
    )


def test_split_manifest_is_stable_and_identifies_partition_changes() -> None:
    first = _split_manifest()
    second = _split_manifest()
    different = build_split_manifest(
        dataset_sha256="dataset-fixture",
        target_column="y",
        train_indices=pd.Index([1, 2, 3, 4]),
        validation_indices=pd.Index([5, 6]),
        test_indices=pd.Index([7, 9]),
        train_size=0.5,
        validation_size=0.25,
        test_size=0.25,
        seed=42,
    )
    assert first["split_manifest_sha256"] == second["split_manifest_sha256"]
    assert first["split_manifest_sha256"] != different["split_manifest_sha256"]
    assert first["partitions"]["test"]["row_count"] == 2


def test_exploratory_evidence_is_labelled_non_independent(tmp_path) -> None:
    evidence = resolve_evaluation_evidence({}, repo_root=tmp_path, split_manifest=_split_manifest())
    assert evidence["classification"] == "historical_exploratory"
    assert evidence["independent_acceptance"] is False


def test_acceptance_mode_requires_matching_external_lock(tmp_path) -> None:
    split = _split_manifest()
    lock_path = tmp_path / "acceptance_lock.json"
    lock_path.write_text(json.dumps({
        "partition_id": "assessor-lock-01",
        "purpose": "independent_acceptance",
        "dataset_sha256": split["dataset_sha256"],
        "split_manifest_sha256": split["split_manifest_sha256"],
        "issued_by": "independent-assessor",
    }), encoding="utf-8")
    evidence = resolve_evaluation_evidence({
        "mode": "acceptance",
        "acceptance_partition_id": "assessor-lock-01",
        "acceptance_lock_path": str(lock_path),
    }, repo_root=tmp_path, split_manifest=split)
    assert evidence["classification"] == "independent_acceptance"
    assert evidence["independent_acceptance"] is True

    with pytest.raises(AcceptanceLockError, match="does not match"):
        resolve_evaluation_evidence({
            "mode": "acceptance",
            "acceptance_partition_id": "different",
            "acceptance_lock_path": str(lock_path),
        }, repo_root=tmp_path, split_manifest=split)


def test_config_rejects_unlocked_acceptance_mode() -> None:
    config = {
        "dataset": {"path": "fixture.csv", "target_column": "y"},
        "split": {"train_size": 0.64, "validation_size": 0.16, "test_size": 0.20, "seed": 42},
        "baseline": {"time_budget_seconds": 1, "estimator_list": ["lrl2"]},
        "results": {"root_dir": "results"},
        "evaluation": {"mode": "acceptance"},
    }
    with pytest.raises(ConfigurationError, match="acceptance_partition_id"):
        validate_config(config)
