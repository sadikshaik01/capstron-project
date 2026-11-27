"""Dataset registration, validation, and provenance helpers.

The search engine deliberately consumes only prepared matrices.  This module
keeps dataset-specific schema rules at the boundary so a compatible local CSV
can be added through configuration rather than by editing the optimizers.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Mapping

import pandas as pd
from pandas.api import types as pdt

from .loader import load_dataset
from .validator import ValidationReport, validate_bank_marketing_dataset, validate_dataset


class DatasetRegistrationError(ValueError):
    """Raised for an unsupported or unsafe dataset registration."""


def fingerprint_file(path: str | Path, *, chunk_size: int = 1024 * 1024) -> str:
    """Return a SHA-256 digest without loading a second copy into memory."""
    digest = sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_and_validate_registered_dataset(
    dataset_config: Mapping[str, Any],
    *,
    dataset_path: str | Path,
) -> tuple[pd.DataFrame, ValidationReport]:
    """Load one configured local labelled dataset and apply its adapter rules.

    ``adapter: bank_marketing`` selects the documented primary schema.
    ``adapter: generic`` applies only schema/domain details present in the
    configuration, enabling future compatible classification datasets without
    special cases in the search engine.
    """
    target = str(dataset_config.get("target_column", "y"))
    delimiter = str(dataset_config.get("delimiter", ","))
    dataframe = load_dataset(dataset_path, target_column=target, delimiter=delimiter)
    adapter = str(dataset_config.get("adapter", "bank_marketing")).lower()
    if adapter == "bank_marketing":
        report = validate_bank_marketing_dataset(dataframe, target_column=target)
    elif adapter == "generic":
        expected_columns = dataset_config.get("expected_columns")
        allowed_values = dataset_config.get("allowed_values")
        allowed_targets = dataset_config.get("allowed_target_values")
        if expected_columns is not None and not isinstance(expected_columns, list):
            raise DatasetRegistrationError("dataset.expected_columns must be a list when supplied.")
        if allowed_values is not None and not isinstance(allowed_values, Mapping):
            raise DatasetRegistrationError("dataset.allowed_values must be a mapping when supplied.")
        report = validate_dataset(
            dataframe,
            target_column=target,
            expected_columns=expected_columns,
            allowed_values=allowed_values,
            expected_target_values=allowed_targets,
            strict_columns=bool(dataset_config.get("strict_columns", False)),
            allow_missing_values=bool(dataset_config.get("allow_missing_values", True)),
            allow_duplicate_rows=bool(dataset_config.get("allow_duplicate_rows", True)),
            require_binary_target=bool(dataset_config.get("require_binary_target", True)),
        )
    else:
        raise DatasetRegistrationError(
            f"Unsupported dataset.adapter {adapter!r}; use 'bank_marketing' or 'generic'."
        )
    report.raise_for_errors()
    return dataframe, report


def build_dataset_manifest(
    dataframe: pd.DataFrame,
    report: ValidationReport,
    dataset_config: Mapping[str, Any],
    *,
    dataset_path: str | Path,
) -> dict[str, Any]:
    """Create JSON-safe provenance/schema evidence for an experiment manifest."""
    path = Path(dataset_path)
    target = str(dataset_config.get("target_column", "y"))
    feature_columns = [column for column in dataframe.columns if column != target]
    numeric_columns = [column for column in feature_columns if pdt.is_numeric_dtype(dataframe[column])]
    categorical_columns = [column for column in feature_columns if column not in numeric_columns]
    metadata = dataset_config.get("metadata", {})
    if metadata is not None and not isinstance(metadata, Mapping):
        raise DatasetRegistrationError("dataset.metadata must be a mapping when supplied.")
    return {
        "name": str((metadata or {}).get("name", path.stem)),
        "adapter": str(dataset_config.get("adapter", "bank_marketing")),
        "path": str(path),
        "sha256": fingerprint_file(path),
        "source_url": (metadata or {}).get("source_url"),
        "version": (metadata or {}).get("version"),
        "license": (metadata or {}).get("license"),
        "access_date": (metadata or {}).get("access_date"),
        "target_column": target,
        "task_type": str((metadata or {}).get("task_type", "binary_classification")),
        "row_count": int(len(dataframe)),
        "column_count": int(dataframe.shape[1]),
        "feature_schema": report.to_dict(),
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "missing_value_policy": dataset_config.get("missing_value_policy", "training_only_imputation"),
        "excluded_features": list(dataset_config.get("excluded_features", [])),
    }


def fingerprint_indices(indices: Any) -> str:
    """Create a stable SHA-256 digest for a partition's source row identities."""
    canonical = "\n".join(str(index) for index in sorted(indices))
    return sha256(canonical.encode("utf-8")).hexdigest()


def build_split_manifest(
    *,
    dataset_sha256: str,
    target_column: str,
    train_indices: Any,
    validation_indices: Any,
    test_indices: Any,
    train_size: float,
    validation_size: float,
    test_size: float,
    seed: int,
) -> dict[str, Any]:
    """Build immutable split evidence without storing customer-level rows.

    The per-partition digests make overlap and later test-partition reuse
    auditable without placing the raw row identities in public artifacts.
    """
    payload = {
        "dataset_sha256": dataset_sha256,
        "target_column": target_column,
        "seed": int(seed),
        "ratios": {
            "train_size": float(train_size),
            "validation_size": float(validation_size),
            "test_size": float(test_size),
        },
        "partitions": {
            "train": {"row_count": int(len(train_indices)), "indices_sha256": fingerprint_indices(train_indices)},
            "validation": {"row_count": int(len(validation_indices)), "indices_sha256": fingerprint_indices(validation_indices)},
            "test": {"row_count": int(len(test_indices)), "indices_sha256": fingerprint_indices(test_indices)},
        },
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return {**payload, "split_manifest_sha256": sha256(canonical.encode("utf-8")).hexdigest()}
