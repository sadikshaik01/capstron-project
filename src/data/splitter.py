"""Deterministic, stratified, leakage-resistant dataset splitting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
from sklearn.model_selection import train_test_split


@dataclass(frozen=True)
class DatasetSplit:
    """Raw features and labels for disjoint train, validation, and test sets.

    Dataframe indices are preserved from the source dataframe, which makes
    accidental overlap easy to audit.  The target is absent from every ``X_*``
    member by construction.
    """

    X_train: pd.DataFrame
    y_train: pd.Series
    X_validation: pd.DataFrame
    y_validation: pd.Series
    X_test: pd.DataFrame
    y_test: pd.Series
    target_column: str
    random_state: int

    @property
    def train_indices(self) -> pd.Index:
        """Source indices assigned to the training partition."""

        return self.X_train.index

    @property
    def validation_indices(self) -> pd.Index:
        """Source indices assigned to the validation partition."""

        return self.X_validation.index

    @property
    def test_indices(self) -> pd.Index:
        """Source indices assigned to the held-out test partition."""

        return self.X_test.index

    @property
    def X_val(self) -> pd.DataFrame:
        """Short alias for consumers that use ``val`` terminology."""

        return self.X_validation

    @property
    def y_val(self) -> pd.Series:
        """Short alias for consumers that use ``val`` terminology."""

        return self.y_validation

    def assert_no_overlap(self) -> None:
        """Raise if any source row appears in more than one split."""

        partitions = {
            "train": self.train_indices,
            "validation": self.validation_indices,
            "test": self.test_indices,
        }
        names = tuple(partitions)
        for position, left_name in enumerate(names):
            for right_name in names[position + 1 :]:
                overlap = partitions[left_name].intersection(partitions[right_name])
                if not overlap.empty:
                    raise AssertionError(
                        f"{left_name} and {right_name} share {len(overlap)} source index value(s)."
                    )

    def assert_target_is_excluded(self) -> None:
        """Raise if a feature matrix accidentally contains the target."""

        for name, features in (
            ("X_train", self.X_train),
            ("X_validation", self.X_validation),
            ("X_test", self.X_test),
        ):
            if self.target_column in features.columns:
                raise AssertionError(f"{self.target_column!r} leaked into {name}.")


class SplitConfigurationError(ValueError):
    """Raised when a requested split cannot be stratified safely."""


def _validate_split_sizes(
    train_size: float,
    validation_size: float,
    test_size: float,
) -> None:
    split_sizes = {
        "train_size": train_size,
        "validation_size": validation_size,
        "test_size": test_size,
    }
    if any(not 0.0 < value < 1.0 for value in split_sizes.values()):
        raise SplitConfigurationError("Each split size must be strictly between 0 and 1.")
    total = train_size + validation_size + test_size
    if abs(total - 1.0) > 1e-9:
        raise SplitConfigurationError(
            f"Split sizes must add to 1.0; received {total:.12g}."
        )


def split_dataset(
    dataframe: pd.DataFrame,
    target_column: str = "y",
    *,
    train_size: float = 0.64,
    validation_size: float = 0.16,
    test_size: float = 0.20,
    random_state: int = 42,
) -> DatasetSplit:
    """Create deterministic 64/16/20 stratified train/validation/test splits.

    The hold-out test set is selected first.  The remaining data is split into
    training and validation partitions, with stratification in both stages.
    Only the returned training data should ever be used to *fit* preprocessing
    or search models; use validation for model selection and test only once for
    final evaluation.

    A unique dataframe index is required so overlap assertions are unambiguous
    and original row identities remain available for audit.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas.DataFrame")
    if target_column not in dataframe.columns:
        raise SplitConfigurationError(f"Target column {target_column!r} is missing.")
    if not dataframe.index.is_unique:
        raise SplitConfigurationError(
            "dataframe index must be unique to preserve auditable split identities."
        )
    _validate_split_sizes(train_size, validation_size, test_size)

    target = dataframe[target_column]
    if target.isna().any():
        raise SplitConfigurationError("Cannot stratify when the target contains missing values.")
    class_counts = target.value_counts()
    if len(class_counts) < 2:
        raise SplitConfigurationError("Stratified classification needs at least two target classes.")
    if int(class_counts.min()) < 3:
        raise SplitConfigurationError(
            "Each target class needs at least three rows for train/validation/test stratification."
        )

    row_positions = list(range(len(dataframe)))
    try:
        development_positions, test_positions = train_test_split(
            row_positions,
            test_size=test_size,
            random_state=random_state,
            shuffle=True,
            stratify=target,
        )
        development_target = target.iloc[development_positions]
        validation_fraction_of_development = validation_size / (train_size + validation_size)
        train_positions, validation_positions = train_test_split(
            development_positions,
            test_size=validation_fraction_of_development,
            random_state=random_state + 1,
            shuffle=True,
            stratify=development_target,
        )
    except ValueError as exc:
        raise SplitConfigurationError(
            "Unable to create the requested stratified split. Increase the dataset size "
            "or the number of examples in each class."
        ) from exc

    features = dataframe.drop(columns=[target_column])
    result = DatasetSplit(
        X_train=features.iloc[train_positions].copy(),
        y_train=target.iloc[train_positions].copy(),
        X_validation=features.iloc[validation_positions].copy(),
        y_validation=target.iloc[validation_positions].copy(),
        X_test=features.iloc[test_positions].copy(),
        y_test=target.iloc[test_positions].copy(),
        target_column=target_column,
        random_state=random_state,
    )
    result.assert_no_overlap()
    result.assert_target_is_excluded()
    return result

