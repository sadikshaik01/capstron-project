"""Generic and Bank Marketing-specific dataset validation.

Validation reports observed properties instead of silently coercing data.  The
generic validator is useful for synthetic/unit-test datasets and for future
datasets; the Bank Marketing wrapper captures the documented primary schema.
Neither function assumes the exact row count of a full download, so the same
checks are useful for approved samples and test fixtures.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any, Literal

import pandas as pd
from pandas.api import types as pdt


BANK_MARKETING_COLUMNS: tuple[str, ...] = (
    "age",
    "job",
    "marital",
    "education",
    "default",
    "balance",
    "housing",
    "loan",
    "contact",
    "day",
    "month",
    "duration",
    "campaign",
    "pdays",
    "previous",
    "poutcome",
    "y",
)
"""Columns documented for the primary UCI Bank Marketing data file."""

BANK_MARKETING_NUMERIC_COLUMNS: tuple[str, ...] = (
    "age",
    "balance",
    "day",
    "duration",
    "campaign",
    "pdays",
    "previous",
)

BANK_MARKETING_TARGET_VALUES: tuple[str, str] = ("no", "yes")

# These domains come from the dataset documentation.  Unknown categories remain
# valid input values in generic validation; this map is used only by the Bank
# Marketing-specific wrapper to catch malformed categorical labels.
BANK_MARKETING_ALLOWED_VALUES: dict[str, tuple[str, ...]] = {
    "default": ("no", "yes"),
    "housing": ("no", "yes"),
    "loan": ("no", "yes"),
    "contact": ("cellular", "telephone", "unknown"),
    "month": (
        "jan",
        "feb",
        "mar",
        "apr",
        "may",
        "jun",
        "jul",
        "aug",
        "sep",
        "oct",
        "nov",
        "dec",
    ),
    "poutcome": ("failure", "other", "success", "unknown"),
    "y": BANK_MARKETING_TARGET_VALUES,
}


@dataclass(frozen=True)
class ValidationIssue:
    """One actionable validation finding."""

    code: str
    message: str
    severity: Literal["error", "warning"]
    column: str | None = None


@dataclass(frozen=True)
class ValidationReport:
    """Observed dataset characteristics and validation findings.

    Values are plain Python types where practical so callers can serialize the
    report in experiment metadata without a custom pandas encoder.
    """

    row_count: int
    column_count: int
    columns: tuple[str, ...]
    dtypes: dict[str, str]
    missing_values: dict[str, int]
    duplicate_row_count: int
    target_distribution: dict[str, int]
    target_proportions: dict[str, float]
    constant_columns: tuple[str, ...]
    unexpected_columns: tuple[str, ...]
    issues: tuple[ValidationIssue, ...]

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        """Return issues that make the dataset unsuitable for the requested use."""

        return tuple(issue for issue in self.issues if issue.severity == "error")

    @property
    def warnings(self) -> tuple[ValidationIssue, ...]:
        """Return non-fatal observations requiring human review."""

        return tuple(issue for issue in self.issues if issue.severity == "warning")

    @property
    def is_valid(self) -> bool:
        """Whether the report contains no error-level issues."""

        return not self.errors

    def raise_for_errors(self) -> None:
        """Raise a concise exception if error-level validation findings exist."""

        if self.errors:
            details = "; ".join(issue.message for issue in self.errors)
            raise DatasetValidationError(details, report=self)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-friendly representation of this report."""

        return {
            "row_count": self.row_count,
            "column_count": self.column_count,
            "columns": list(self.columns),
            "dtypes": dict(self.dtypes),
            "missing_values": dict(self.missing_values),
            "duplicate_row_count": self.duplicate_row_count,
            "target_distribution": dict(self.target_distribution),
            "target_proportions": dict(self.target_proportions),
            "constant_columns": list(self.constant_columns),
            "unexpected_columns": list(self.unexpected_columns),
            "issues": [
                {
                    "code": issue.code,
                    "message": issue.message,
                    "severity": issue.severity,
                    "column": issue.column,
                }
                for issue in self.issues
            ],
            "is_valid": self.is_valid,
        }


class DatasetValidationError(ValueError):
    """Raised when a caller elects to fail on an invalid validation report."""

    def __init__(self, message: str, *, report: ValidationReport | None = None) -> None:
        super().__init__(message)
        self.report = report


def _stringify_value(value: Any) -> str:
    """Produce stable, human-readable labels for distribution dictionaries."""

    if pd.isna(value):
        return "<missing>"
    return str(value)


def _dtype_matches(series: pd.Series, expectation: Any) -> bool:
    """Match a pandas series against a dtype name or a broad dtype family."""

    if expectation in {"numeric", "number"}:
        return pdt.is_numeric_dtype(series)
    if expectation in {"categorical", "category", "string", "object"}:
        return pdt.is_object_dtype(series) or pdt.is_string_dtype(series) or pdt.is_categorical_dtype(series)
    if expectation in {"boolean", "bool"}:
        return pdt.is_bool_dtype(series)
    try:
        return pdt.is_dtype_equal(series.dtype, expectation)
    except TypeError:
        return str(series.dtype) == str(expectation)


def validate_dataset(
    dataframe: pd.DataFrame,
    target_column: str = "y",
    *,
    expected_columns: Collection[str] | None = None,
    required_columns: Collection[str] | None = None,
    expected_dtypes: Mapping[str, Any] | None = None,
    allowed_values: Mapping[str, Collection[Any]] | None = None,
    expected_target_values: Collection[Any] | None = None,
    expected_row_count: int | None = None,
    expected_column_count: int | None = None,
    strict_columns: bool = False,
    allow_missing_values: bool = True,
    allow_duplicate_rows: bool = True,
    require_binary_target: bool = True,
    raise_on_error: bool = False,
) -> ValidationReport:
    """Inspect a labelled classification dataframe without changing it.

    ``expected_*`` options are opt-in because an exact full-file row count or a
    strict schema would make unit tests and approved samples unnecessarily
    brittle.  Use :func:`validate_bank_marketing_dataset` for the documented
    Bank Marketing columns and domains.
    """

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas.DataFrame")

    columns = tuple(map(str, dataframe.columns))
    dtypes = {str(column): str(dtype) for column, dtype in dataframe.dtypes.items()}
    missing_values = {str(column): int(count) for column, count in dataframe.isna().sum().items()}
    duplicate_row_count = int(dataframe.duplicated().sum())
    constant_columns = tuple(
        str(column)
        for column in dataframe.columns
        if dataframe[column].nunique(dropna=False) <= 1
    )
    issues: list[ValidationIssue] = []

    if dataframe.empty:
        issues.append(
            ValidationIssue(
                code="empty_dataset",
                message="Dataset has no rows.",
                severity="error",
            )
        )

    if target_column not in dataframe.columns:
        issues.append(
            ValidationIssue(
                code="missing_target",
                message=f"Required target column {target_column!r} is missing.",
                severity="error",
                column=target_column,
            )
        )
        target_distribution: dict[str, int] = {}
        target_proportions: dict[str, float] = {}
    else:
        target = dataframe[target_column]
        target_counts = target.value_counts(dropna=False)
        target_distribution = {
            _stringify_value(value): int(count) for value, count in target_counts.items()
        }
        denominator = len(target)
        target_proportions = {
            label: (count / denominator if denominator else 0.0)
            for label, count in target_distribution.items()
        }
        if target.isna().any():
            issues.append(
                ValidationIssue(
                    code="missing_target_values",
                    message=f"Target column {target_column!r} contains missing values.",
                    severity="error",
                    column=target_column,
                )
            )
        observed_target_values = target.dropna().nunique()
        if observed_target_values < 2:
            issues.append(
                ValidationIssue(
                    code="single_class_target",
                    message=f"Target column {target_column!r} has fewer than two observed classes.",
                    severity="error",
                    column=target_column,
                )
            )
        elif require_binary_target and observed_target_values != 2:
            issues.append(
                ValidationIssue(
                    code="non_binary_target",
                    message=(
                        f"Target column {target_column!r} has {observed_target_values} classes; "
                        "a binary target was required."
                    ),
                    severity="error",
                    column=target_column,
                )
            )

    expected_set = set(expected_columns) if expected_columns is not None else set()
    required_set = set(required_columns) if required_columns is not None else set()
    if expected_columns is not None:
        required_set.update(expected_set)
    missing_required = sorted(required_set.difference(dataframe.columns))
    for column in missing_required:
        issues.append(
            ValidationIssue(
                code="missing_required_column",
                message=f"Required column {column!r} is missing.",
                severity="error",
                column=column,
            )
        )

    unexpected_columns = tuple(sorted(set(dataframe.columns).difference(expected_set))) if expected_set else ()
    if unexpected_columns:
        severity: Literal["error", "warning"] = "error" if strict_columns else "warning"
        issues.append(
            ValidationIssue(
                code="unexpected_columns",
                message=f"Unexpected columns: {', '.join(map(str, unexpected_columns))}.",
                severity=severity,
            )
        )

    if expected_row_count is not None and len(dataframe) != expected_row_count:
        issues.append(
            ValidationIssue(
                code="unexpected_row_count",
                message=(
                    f"Expected {expected_row_count} rows but observed {len(dataframe)}."
                ),
                severity="warning",
            )
        )
    if expected_column_count is not None and dataframe.shape[1] != expected_column_count:
        issues.append(
            ValidationIssue(
                code="unexpected_column_count",
                message=(
                    f"Expected {expected_column_count} columns but observed {dataframe.shape[1]}."
                ),
                severity="warning",
            )
        )

    if expected_dtypes:
        for column, expectation in expected_dtypes.items():
            if column in dataframe.columns and not _dtype_matches(dataframe[column], expectation):
                issues.append(
                    ValidationIssue(
                        code="unexpected_dtype",
                        message=(
                            f"Column {column!r} has dtype {dataframe[column].dtype!s}; "
                            f"expected {expectation!r}."
                        ),
                        severity="error",
                        column=str(column),
                    )
                )

    all_allowed_values: dict[str, Collection[Any]] = dict(allowed_values or {})
    if expected_target_values is not None:
        all_allowed_values[target_column] = expected_target_values
    for column, allowed in all_allowed_values.items():
        if column not in dataframe.columns:
            continue
        allowed_set = set(allowed)
        invalid_mask = dataframe[column].notna() & ~dataframe[column].isin(allowed_set)
        if invalid_mask.any():
            values = tuple(
                sorted({_stringify_value(value) for value in dataframe.loc[invalid_mask, column]})
            )
            shown_values = ", ".join(values[:5])
            suffix = " ..." if len(values) > 5 else ""
            issues.append(
                ValidationIssue(
                    code="invalid_values",
                    message=(
                        f"Column {column!r} contains values outside its allowed domain: "
                        f"{shown_values}{suffix}."
                    ),
                    severity="error",
                    column=str(column),
                )
            )

    for column, count in missing_values.items():
        if count:
            issues.append(
                ValidationIssue(
                    code="missing_values",
                    message=f"Column {column!r} contains {count} missing value(s).",
                    severity="error" if not allow_missing_values else "warning",
                    column=column,
                )
            )

    if duplicate_row_count:
        issues.append(
            ValidationIssue(
                code="duplicate_rows",
                message=f"Dataset contains {duplicate_row_count} duplicate row(s).",
                severity="error" if not allow_duplicate_rows else "warning",
            )
        )
    for column in constant_columns:
        issues.append(
            ValidationIssue(
                code="constant_column",
                message=f"Column {column!r} has a single observed value.",
                severity="warning",
                column=column,
            )
        )

    report = ValidationReport(
        row_count=len(dataframe),
        column_count=dataframe.shape[1],
        columns=columns,
        dtypes=dtypes,
        missing_values=missing_values,
        duplicate_row_count=duplicate_row_count,
        target_distribution=target_distribution,
        target_proportions=target_proportions,
        constant_columns=constant_columns,
        unexpected_columns=unexpected_columns,
        issues=tuple(issues),
    )
    if raise_on_error:
        report.raise_for_errors()
    return report


def validate_bank_marketing_dataset(
    dataframe: pd.DataFrame,
    *,
    target_column: str = "y",
    strict_columns: bool = True,
    allow_missing_values: bool = True,
    allow_duplicate_rows: bool = True,
    raise_on_error: bool = False,
) -> ValidationReport:
    """Validate the documented schema of a Bank Marketing labelled dataset.

    This deliberately does *not* require exactly 45,211 rows: the repository
    also contains an approved 10% sample and unit tests should use small
    fixtures.  It does require the known 17-column schema by default.
    """

    expected_dtypes = {column: "numeric" for column in BANK_MARKETING_NUMERIC_COLUMNS}
    return validate_dataset(
        dataframe,
        target_column=target_column,
        expected_columns=BANK_MARKETING_COLUMNS,
        expected_dtypes=expected_dtypes,
        allowed_values=BANK_MARKETING_ALLOWED_VALUES,
        expected_target_values=BANK_MARKETING_TARGET_VALUES,
        expected_column_count=len(BANK_MARKETING_COLUMNS),
        strict_columns=strict_columns,
        allow_missing_values=allow_missing_values,
        allow_duplicate_rows=allow_duplicate_rows,
        require_binary_target=True,
        raise_on_error=raise_on_error,
    )

