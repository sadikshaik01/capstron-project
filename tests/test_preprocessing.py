"""Tests that preprocessing is reusable and fitted on training data only."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data.preprocessing import build_preprocessor, fit_transform_splits
from src.data.splitter import DatasetSplit


def _manual_split() -> DatasetSplit:
    # The validation job is intentionally unseen during fitting.  The missing
    # training age has median 2.0 if, and only if, train values fit the imputer.
    X_train = pd.DataFrame(
        {
            "age": [1.0, 3.0, np.nan, 5.0],
            "job": ["admin.", "services", "admin.", None],
            "duration": [100, 200, 300, 400],
        },
        index=[10, 11, 12, 13],
    )
    X_validation = pd.DataFrame(
        {"age": [10_000.0], "job": ["unseen-job"], "duration": [999]}, index=[20]
    )
    X_test = pd.DataFrame(
        {"age": [20_000.0], "job": ["admin."], "duration": [888]}, index=[30]
    )
    return DatasetSplit(
        X_train=X_train,
        y_train=pd.Series(["no", "yes", "no", "yes"], index=X_train.index, name="y"),
        X_validation=X_validation,
        y_validation=pd.Series(["no"], index=X_validation.index, name="y"),
        X_test=X_test,
        y_test=pd.Series(["yes"], index=X_test.index, name="y"),
        target_column="y",
        random_state=42,
    )


def _dense(matrix):
    return matrix.toarray() if hasattr(matrix, "toarray") else np.asarray(matrix)


def test_default_pipeline_excludes_duration_and_transforms_unseen_categories() -> None:
    prepared = fit_transform_splits(_manual_split())

    assert prepared.X_train.shape[0] == 4
    assert prepared.X_validation.shape[0] == 1
    assert prepared.X_test.shape[0] == 1
    assert prepared.X_train.shape[1] == prepared.X_validation.shape[1] == prepared.X_test.shape[1]
    assert "duration" not in prepared.input_features
    assert prepared.excluded_features == ("duration",)
    assert all("duration" not in name for name in prepared.feature_names_out)
    assert any("job" in name for name in prepared.feature_names_out)


def test_imputation_statistics_are_fit_on_training_partition_only() -> None:
    prepared = fit_transform_splits(_manual_split())
    feature_index = prepared.feature_names_out.index("numeric__age")
    transformed_train = _dense(prepared.X_train)

    # Median of [1, 3, 5] is 3.  Huge validation/test values must not influence it.
    assert transformed_train[2, feature_index] == 3.0


def test_build_preprocessor_automatically_omits_target_and_custom_exclusions() -> None:
    training = _manual_split().X_train.assign(y=["no", "yes", "no", "yes"])
    preprocessor = build_preprocessor(
        training,
        excluded_features=("duration", "job"),
        target_column="y",
        scale_numeric=True,
    )
    transformed = preprocessor.fit_transform(training)
    names = tuple(preprocessor.get_feature_names_out())

    assert transformed.shape == (4, 1)
    assert names == ("numeric__age",)

