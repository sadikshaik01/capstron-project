"""Reusable, training-only preprocessing for tabular classification.

The Bank Marketing ``duration`` feature is known only after a customer call.
It is excluded by default for the primary pre-contact experiment.  The
exclusion is configurable because a separate, explicitly labelled post-call
study may choose a different feature policy.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Iterable

import pandas as pd
from pandas.api import types as pdt
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

if TYPE_CHECKING:
    from .splitter import DatasetSplit


DEFAULT_EXCLUDED_FEATURES: tuple[str, ...] = ("duration",)


@dataclass(frozen=True)
class PreprocessedSplit:
    """A fitted preprocessor and consistently transformed split matrices.

    ``preprocessor`` is fitted only on ``X_train``.  Validation and test data
    are transformed with that already-fitted object, preventing distributional
    leakage from either evaluation partition.
    """

    preprocessor: ColumnTransformer
    X_train: Any
    X_validation: Any
    X_test: Any
    y_train: pd.Series
    y_validation: pd.Series
    y_test: pd.Series
    input_features: tuple[str, ...]
    excluded_features: tuple[str, ...]
    feature_names_out: tuple[str, ...]

    @property
    def X_val(self) -> Any:
        """Short alias for consumers that use ``val`` terminology."""

        return self.X_validation

    @property
    def y_val(self) -> pd.Series:
        """Short alias for consumers that use ``val`` terminology."""

        return self.y_validation


def _as_dataframe(features: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(features, pd.DataFrame):
        raise TypeError("features must be a pandas.DataFrame")
    if features.shape[1] == 0:
        raise ValueError("features must contain at least one column")
    return features


def _selected_feature_columns(
    features: pd.DataFrame,
    excluded_features: Iterable[str],
    target_column: str | None,
) -> tuple[list[str], tuple[str, ...]]:
    excluded = tuple(dict.fromkeys(str(column) for column in excluded_features))
    excluded_set = set(excluded)
    if target_column is not None:
        excluded_set.add(target_column)

    selected = [str(column) for column in features.columns if str(column) not in excluded_set]
    if not selected:
        raise ValueError(
            "No usable feature columns remain after applying excluded_features and target_column."
        )
    present_exclusions = tuple(str(column) for column in features.columns if str(column) in excluded_set)
    return selected, present_exclusions


def build_preprocessor(
    features: pd.DataFrame,
    *,
    excluded_features: Iterable[str] = DEFAULT_EXCLUDED_FEATURES,
    target_column: str | None = "y",
    scale_numeric: bool = False,
) -> ColumnTransformer:
    """Build an unfitted sklearn ``ColumnTransformer`` from training columns.

    Categorical columns receive a constant missing-value marker followed by
    one-hot encoding with ``handle_unknown='ignore'``.  Numeric columns receive
    median imputation and optional standardization.  It is intentionally
    *unfitted*: call :func:`fit_transform_splits` or fit it on training features
    only.
    """

    features = _as_dataframe(features)
    selected_columns, _ = _selected_feature_columns(features, excluded_features, target_column)

    numeric_columns = [
        column for column in selected_columns if pdt.is_numeric_dtype(features[column])
    ]
    categorical_columns = [column for column in selected_columns if column not in numeric_columns]

    transformers: list[tuple[str, Pipeline, list[str]]] = []
    if numeric_columns:
        numeric_steps: list[tuple[str, Any]] = [("imputer", SimpleImputer(strategy="median"))]
        if scale_numeric:
            numeric_steps.append(("scaler", StandardScaler()))
        transformers.append(("numeric", Pipeline(steps=numeric_steps), numeric_columns))
    if categorical_columns:
        categorical_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="constant", fill_value="__missing__")),
                ("encoder", OneHotEncoder(handle_unknown="ignore")),
            ]
        )
        transformers.append(("categorical", categorical_pipeline, categorical_columns))

    if not transformers:  # Defensive: selected_columns guarantees one category above.
        raise ValueError("No numeric or categorical columns were available for preprocessing.")

    return ColumnTransformer(
        transformers=transformers,
        remainder="drop",
        verbose_feature_names_out=True,
    )


def fit_transform_splits(
    split: "DatasetSplit",
    *,
    excluded_features: Iterable[str] = DEFAULT_EXCLUDED_FEATURES,
    target_column: str | None = None,
    scale_numeric: bool = False,
) -> PreprocessedSplit:
    """Fit preprocessing on training features and transform all three splits.

    Parameters are intentionally derived from ``split`` rather than accepting
    a pre-fitted transformer.  That keeps the standard path leakage-safe: no
    validation or test values participate in imputation, scaling, or encoding
    statistics.
    """

    required_attributes = (
        "X_train",
        "y_train",
        "X_validation",
        "y_validation",
        "X_test",
        "y_test",
        "target_column",
    )
    missing_attributes = [name for name in required_attributes if not hasattr(split, name)]
    if missing_attributes:
        raise TypeError(
            "split must provide DatasetSplit-compatible attributes: "
            + ", ".join(missing_attributes)
        )

    target_name = split.target_column if target_column is None else target_column
    for partition_name, matrix in (
        ("X_train", split.X_train),
        ("X_validation", split.X_validation),
        ("X_test", split.X_test),
    ):
        _as_dataframe(matrix)
        if target_name in matrix.columns:
            raise ValueError(f"{target_name!r} must not appear in {partition_name}.")

    preprocessor = build_preprocessor(
        split.X_train,
        excluded_features=excluded_features,
        target_column=target_name,
        scale_numeric=scale_numeric,
    )
    # Fit exactly once, on train.  All evaluation data uses transform only.
    X_train = preprocessor.fit_transform(split.X_train)
    X_validation = preprocessor.transform(split.X_validation)
    X_test = preprocessor.transform(split.X_test)

    selected_columns, present_exclusions = _selected_feature_columns(
        split.X_train,
        excluded_features,
        target_name,
    )
    try:
        feature_names_out = tuple(str(name) for name in preprocessor.get_feature_names_out())
    except AttributeError:  # Compatibility fallback for older sklearn releases.
        feature_names_out = tuple(selected_columns)

    return PreprocessedSplit(
        preprocessor=preprocessor,
        X_train=X_train,
        X_validation=X_validation,
        X_test=X_test,
        y_train=split.y_train.copy(),
        y_validation=split.y_validation.copy(),
        y_test=split.y_test.copy(),
        input_features=tuple(selected_columns),
        excluded_features=present_exclusions,
        feature_names_out=feature_names_out,
    )

