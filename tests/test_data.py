"""Tests for raw CSV loading and data validation using small synthetic fixtures."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data.loader import DataLoadingError, load_dataset
from src.data.validator import (
    DatasetValidationError,
    validate_bank_marketing_dataset,
    validate_dataset,
)


def _binary_fixture() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "age": [22, 31, 45, 52, 28, 39],
            "job": ["student", "admin.", "services", "management", "student", "admin."],
            "y": ["no", "yes", "no", "yes", "no", "yes"],
        }
    )


def _bank_marketing_fixture() -> pd.DataFrame:
    """A valid tiny schema fixture; no test depends on a 45,211-row download."""

    return pd.DataFrame(
        {
            "age": [20, 31, 44, 57],
            "job": ["student", "admin.", "services", "management"],
            "marital": ["single", "married", "single", "divorced"],
            "education": ["secondary", "tertiary", "primary", "tertiary"],
            "default": ["no", "no", "no", "yes"],
            "balance": [10, 1100, -15, 2340],
            "housing": ["yes", "no", "yes", "no"],
            "loan": ["no", "yes", "no", "no"],
            "contact": ["cellular", "telephone", "unknown", "cellular"],
            "day": [1, 4, 16, 30],
            "month": ["jan", "feb", "mar", "apr"],
            "duration": [45, 96, 132, 250],
            "campaign": [1, 2, 3, 1],
            "pdays": [-1, 10, 20, -1],
            "previous": [0, 1, 2, 0],
            "poutcome": ["unknown", "failure", "success", "other"],
            "y": ["no", "yes", "no", "yes"],
        }
    )


def test_load_dataset_reads_semicolon_csv_and_preserves_literal_unknown(tmp_path) -> None:
    source = _binary_fixture()
    source.loc[0, "job"] = "unknown"
    csv_path = tmp_path / "bank-small.csv"
    source.to_csv(csv_path, sep=";", index=False)

    loaded = load_dataset(csv_path)

    pd.testing.assert_frame_equal(loaded, source)
    assert loaded.loc[0, "job"] == "unknown"


def test_load_dataset_rejects_missing_file_and_missing_target(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "not-present.csv")

    csv_path = tmp_path / "unlabelled.csv"
    pd.DataFrame({"age": [25, 36]}).to_csv(csv_path, sep=";", index=False)
    with pytest.raises(DataLoadingError, match="Expected target column"):
        load_dataset(csv_path)


def test_generic_validation_reports_characteristics_and_nonfatal_findings() -> None:
    dataframe = _binary_fixture().assign(constant="same")
    report = validate_dataset(
        dataframe,
        expected_columns=("age", "job", "y", "constant"),
        expected_dtypes={"age": "numeric", "job": "categorical"},
        expected_target_values=("no", "yes"),
    )

    assert report.is_valid
    assert report.row_count == len(dataframe)
    assert report.column_count == dataframe.shape[1]
    assert report.dtypes["age"].startswith("int")
    assert report.missing_values["job"] == 0
    assert report.target_distribution == {"no": 3, "yes": 3}
    assert report.target_proportions == {"no": 0.5, "yes": 0.5}
    assert report.constant_columns == ("constant",)
    assert any(issue.code == "constant_column" for issue in report.warnings)
    assert report.to_dict()["is_valid"] is True


def test_validation_detects_target_and_domain_errors() -> None:
    dataframe = _binary_fixture()
    dataframe.loc[0, "y"] = "maybe"
    dataframe.loc[1, "age"] = None

    report = validate_dataset(
        dataframe,
        expected_target_values=("no", "yes"),
        allow_missing_values=False,
    )

    assert not report.is_valid
    assert {issue.code for issue in report.errors} >= {"invalid_values", "missing_values"}
    with pytest.raises(DatasetValidationError):
        report.raise_for_errors()
    with pytest.raises(DatasetValidationError):
        validate_dataset(dataframe.drop(columns="y"), raise_on_error=True)


def test_bank_marketing_validator_uses_schema_not_exact_download_size() -> None:
    report = validate_bank_marketing_dataset(_bank_marketing_fixture())

    assert report.is_valid
    assert report.row_count == 4
    assert report.column_count == 17
    assert report.target_distribution == {"no": 2, "yes": 2}


def test_strict_schema_marks_unexpected_columns_as_errors() -> None:
    dataframe = _bank_marketing_fixture().assign(unexpected_feature=1)

    strict_report = validate_bank_marketing_dataset(dataframe, strict_columns=True)
    permissive_report = validate_bank_marketing_dataset(dataframe, strict_columns=False)

    assert "unexpected_feature" in strict_report.unexpected_columns
    assert any(issue.code == "unexpected_columns" for issue in strict_report.errors)
    assert permissive_report.is_valid
    assert any(issue.code == "unexpected_columns" for issue in permissive_report.warnings)

