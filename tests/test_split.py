"""Tests for deterministic, stratified, leakage-resistant 64/16/20 splits."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.splitter import SplitConfigurationError, split_dataset


def _classification_dataframe(rows: int = 100) -> pd.DataFrame:
    target = np.array(["no"] * (rows // 2) + ["yes"] * (rows - rows // 2))
    return pd.DataFrame(
        {
            "age": np.arange(rows) + 20,
            "job": np.where(np.arange(rows) % 2 == 0, "admin.", "services"),
            "duration": np.arange(rows) + 1,
            "y": target,
        },
        index=pd.Index(np.arange(1000, 1000 + rows), name="source_row"),
    )


def test_split_has_requested_ratios_stratification_and_no_overlap() -> None:
    dataframe = _classification_dataframe()
    split = split_dataset(dataframe, random_state=7)

    assert len(split.X_train) == len(split.y_train) == 64
    assert len(split.X_validation) == len(split.y_validation) == 16
    assert len(split.X_test) == len(split.y_test) == 20
    assert set(split.y_train) == set(split.y_validation) == set(split.y_test) == {"no", "yes"}
    assert split.y_train.value_counts().to_dict() == {"no": 32, "yes": 32}
    assert split.y_validation.value_counts().to_dict() == {"no": 8, "yes": 8}
    assert split.y_test.value_counts().to_dict() == {"no": 10, "yes": 10}
    assert set(split.train_indices).isdisjoint(split.validation_indices)
    assert set(split.train_indices).isdisjoint(split.test_indices)
    assert set(split.validation_indices).isdisjoint(split.test_indices)
    assert set(split.train_indices) | set(split.validation_indices) | set(split.test_indices) == set(dataframe.index)
    split.assert_no_overlap()


def test_split_is_deterministic_and_removes_target_from_every_feature_matrix() -> None:
    dataframe = _classification_dataframe()
    first = split_dataset(dataframe, random_state=123)
    second = split_dataset(dataframe, random_state=123)
    different_seed = split_dataset(dataframe, random_state=124)

    assert first.train_indices.equals(second.train_indices)
    assert first.validation_indices.equals(second.validation_indices)
    assert first.test_indices.equals(second.test_indices)
    assert not first.train_indices.equals(different_seed.train_indices)
    for features in (first.X_train, first.X_validation, first.X_test):
        assert "y" not in features.columns
    first.assert_target_is_excluded()


def test_split_rejects_invalid_or_unauditable_input() -> None:
    dataframe = _classification_dataframe()
    with pytest.raises(SplitConfigurationError, match="add to 1.0"):
        split_dataset(dataframe, train_size=0.6, validation_size=0.2, test_size=0.1)
    with pytest.raises(SplitConfigurationError, match="Target column"):
        split_dataset(dataframe.drop(columns="y"))
    with pytest.raises(SplitConfigurationError, match="index must be unique"):
        split_dataset(dataframe.set_axis([0] * len(dataframe), axis="index"))

