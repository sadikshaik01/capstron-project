"""Dataset loading helpers for the Bank Marketing experiments.

The UCI Bank Marketing files bundled with this project are semicolon-delimited
CSV files.  This module deliberately does not alter source values (for example,
the literal ``"unknown"`` category remains a category rather than becoming a
missing value), so validation and preprocessing can make those decisions
explicitly and reproducibly.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


DEFAULT_BANK_MARKETING_PATH = Path("bank") / "bank-full.csv"


class DataLoadingError(ValueError):
    """Raised when a tabular dataset cannot safely be loaded."""


def load_dataset(
    path: str | Path = DEFAULT_BANK_MARKETING_PATH,
    *,
    target_column: str = "y",
    delimiter: str = ";",
    encoding: str = "utf-8-sig",
    verify_target: bool = True,
    **read_csv_kwargs: Any,
) -> pd.DataFrame:
    """Load a CSV dataset without modifying its raw values.

    Parameters
    ----------
    path:
        File to load.  The default reflects the primary Bank Marketing file
        discovered in this repository.
    target_column:
        Column required for a supervised classification dataset when
        ``verify_target`` is true.
    delimiter:
        CSV delimiter.  Bank Marketing uses ``;`` rather than a comma.
    encoding:
        ``utf-8-sig`` handles either ordinary UTF-8 or a UTF-8 byte-order mark
        in a header without changing ordinary data.
    verify_target:
        Set false only for an intentionally unlabeled inference dataset.
    **read_csv_kwargs:
        Additional pandas ``read_csv`` options.  ``sep`` and ``encoding`` are
        controlled by the explicit arguments above and cannot be overridden.

    Returns
    -------
    pandas.DataFrame
        The loaded data, preserving the file's original column names and
        values.
    """

    dataset_path = Path(path).expanduser()
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset file does not exist: {dataset_path}")
    if not dataset_path.is_file():
        raise DataLoadingError(f"Dataset path is not a file: {dataset_path}")
    if not delimiter:
        raise DataLoadingError("delimiter must be a non-empty string")

    conflicting_options = {"sep", "delimiter", "encoding"}.intersection(read_csv_kwargs)
    if conflicting_options:
        names = ", ".join(sorted(conflicting_options))
        raise DataLoadingError(
            f"Pass {names} through the named load_dataset arguments, not read_csv_kwargs."
        )

    try:
        dataframe = pd.read_csv(
            dataset_path,
            sep=delimiter,
            encoding=encoding,
            **read_csv_kwargs,
        )
    except (OSError, UnicodeError, pd.errors.ParserError) as exc:
        raise DataLoadingError(f"Unable to load dataset {dataset_path}: {exc}") from exc

    if dataframe.columns.empty:
        raise DataLoadingError(f"Dataset {dataset_path} has no columns.")
    if verify_target and target_column not in dataframe.columns:
        available = ", ".join(map(str, dataframe.columns))
        raise DataLoadingError(
            f"Expected target column {target_column!r} was not found in {dataset_path}. "
            f"Available columns: {available}"
        )

    return dataframe

