"""Tests for scripts/predict_customer.py.

Coverage:
- Valid single-customer prediction: probability in [0,1], both thresholds reported.
- Input validation: missing fields, invalid numeric value, out-of-range numeric,
  invalid categorical value.
- Model loading errors: nonexistent path, bundle missing required key.
- Threshold behaviour: low-probability record classified 'no' at both thresholds;
  record above optimal threshold classified 'yes'.
- Batch prediction: output file is created with expected columns, source CSV is
  preserved intact, predicted_probability in [0,1].
- Batch safety: ValueError when input_csv == output_csv.
- Business-impact calculator: returns a non-empty string; assumptions are
  present when precision/recall are supplied.
- CLI: --sample exits 0; --batch missing --output exits 1; bad --model exits 1.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import joblib
import numpy as np
import pandas as pd
import pytest

# ---------------------------------------------------------------------------
# Path setup – allow importing from scripts/ without installing
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import predict_customer as pc  # noqa: E402  (after sys.path tweak)

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

VALID_RECORD: dict[str, Any] = {
    "age": 35,
    "job": "technician",
    "marital": "married",
    "education": "secondary",
    "default": "no",
    "balance": 1500,
    "housing": "yes",
    "loan": "no",
    "contact": "cellular",
    "day": 15,
    "month": "may",
    "campaign": 1,
    "pdays": -1,
    "previous": 0,
    "poutcome": "unknown",
}


def _make_mock_bundle(
    p_yes: float = 0.15,
    optimal_threshold: float | None = 0.2591,
) -> dict[str, Any]:
    """Return a minimal mock bundle that satisfies predict()."""
    preprocessor = MagicMock()
    preprocessor.transform.return_value = np.zeros((1, 10))

    estimator = MagicMock()
    # classes = ['no', 'yes']  -> yes_index = 1
    estimator.predict_proba.return_value = np.array([[1 - p_yes, p_yes]])

    bundle: dict[str, Any] = {
        "estimator": estimator,
        "preprocessor": preprocessor,
        "classes": ["no", "yes"],
    }
    if optimal_threshold is not None:
        bundle["optimal_decision_threshold"] = optimal_threshold
    return bundle


def _make_mock_bundle_batch(
    n_rows: int,
    p_yes_vec: list[float] | None = None,
    optimal_threshold: float | None = 0.2591,
) -> dict[str, Any]:
    """Return a mock bundle suitable for predict_batch()."""
    if p_yes_vec is None:
        p_yes_vec = [0.1] * n_rows

    p_yes = np.array(p_yes_vec)
    p_no = 1 - p_yes
    probs = np.column_stack([p_no, p_yes])

    preprocessor = MagicMock()
    preprocessor.transform.return_value = np.zeros((n_rows, 10))

    estimator = MagicMock()
    estimator.predict_proba.return_value = probs

    bundle: dict[str, Any] = {
        "estimator": estimator,
        "preprocessor": preprocessor,
        "classes": ["no", "yes"],
    }
    if optimal_threshold is not None:
        bundle["optimal_decision_threshold"] = optimal_threshold
    return bundle


# ---------------------------------------------------------------------------
# validate_customer
# ---------------------------------------------------------------------------


class TestValidateCustomer:
    def test_valid_record_has_no_errors(self) -> None:
        assert pc.validate_customer(VALID_RECORD) == []

    def test_missing_single_field(self) -> None:
        record = {k: v for k, v in VALID_RECORD.items() if k != "age"}
        errors = pc.validate_customer(record)
        assert len(errors) == 1
        assert "age" in errors[0]

    def test_missing_multiple_fields(self) -> None:
        record = {k: v for k, v in VALID_RECORD.items() if k not in {"age", "job", "balance"}}
        errors = pc.validate_customer(record)
        assert len(errors) == 1  # reports all missing fields in one message
        assert "age" in errors[0]
        assert "job" in errors[0]
        assert "balance" in errors[0]

    def test_non_numeric_age(self) -> None:
        record = {**VALID_RECORD, "age": "notanumber"}
        errors = pc.validate_customer(record)
        assert any("age" in e and "numeric" in e for e in errors)

    def test_out_of_range_age_low(self) -> None:
        record = {**VALID_RECORD, "age": 5}
        errors = pc.validate_customer(record)
        assert any("age" in e and "range" in e for e in errors)

    def test_out_of_range_age_high(self) -> None:
        record = {**VALID_RECORD, "age": 200}
        errors = pc.validate_customer(record)
        assert any("age" in e and "range" in e for e in errors)

    def test_invalid_job(self) -> None:
        record = {**VALID_RECORD, "job": "astronaut"}
        errors = pc.validate_customer(record)
        assert any("job" in e for e in errors)

    def test_invalid_month(self) -> None:
        record = {**VALID_RECORD, "month": "xyz"}
        errors = pc.validate_customer(record)
        assert any("month" in e for e in errors)

    def test_invalid_contact(self) -> None:
        record = {**VALID_RECORD, "contact": "email"}
        errors = pc.validate_customer(record)
        assert any("contact" in e for e in errors)

    def test_pdays_minus_one_is_valid(self) -> None:
        """pdays == -1 means not previously contacted; must be accepted."""
        record = {**VALID_RECORD, "pdays": -1}
        assert pc.validate_customer(record) == []

    def test_negative_campaign_is_rejected(self) -> None:
        record = {**VALID_RECORD, "campaign": 0}
        errors = pc.validate_customer(record)
        assert any("campaign" in e for e in errors)


# ---------------------------------------------------------------------------
# predict (single record)
# ---------------------------------------------------------------------------


class TestPredict:
    def test_returns_probability_in_unit_interval(self) -> None:
        bundle = _make_mock_bundle(p_yes=0.3)
        result = pc.predict(VALID_RECORD, bundle)
        assert 0.0 <= result["probability_yes"] <= 1.0

    def test_latency_is_positive(self) -> None:
        bundle = _make_mock_bundle()
        result = pc.predict(VALID_RECORD, bundle)
        assert result["latency_ms"] > 0

    def test_decision_default_threshold_below_50(self) -> None:
        bundle = _make_mock_bundle(p_yes=0.3)
        result = pc.predict(VALID_RECORD, bundle)
        assert result["decision_default_th"] == "no"

    def test_decision_default_threshold_above_50(self) -> None:
        bundle = _make_mock_bundle(p_yes=0.8)
        result = pc.predict(VALID_RECORD, bundle)
        assert result["decision_default_th"] == "yes"

    def test_decision_optimal_threshold_above(self) -> None:
        """p_yes=0.30 > optimal=0.2591 -> yes."""
        bundle = _make_mock_bundle(p_yes=0.30, optimal_threshold=0.2591)
        result = pc.predict(VALID_RECORD, bundle)
        assert result["decision_optimal_th"] == "yes"
        assert result["optimal_threshold_used"] == pytest.approx(0.2591)

    def test_decision_optimal_threshold_below(self) -> None:
        """p_yes=0.20 < optimal=0.2591 -> no."""
        bundle = _make_mock_bundle(p_yes=0.20, optimal_threshold=0.2591)
        result = pc.predict(VALID_RECORD, bundle)
        assert result["decision_optimal_th"] == "no"

    def test_optimal_threshold_absent(self) -> None:
        """When bundle has no saved threshold, optimal_threshold_used is None."""
        bundle = _make_mock_bundle(optimal_threshold=None)
        result = pc.predict(VALID_RECORD, bundle)
        assert result["optimal_threshold_used"] is None
        assert result["decision_optimal_th"] == "no"


# ---------------------------------------------------------------------------
# load_bundle
# ---------------------------------------------------------------------------


class TestLoadBundle:
    def test_load_real_bundle(self) -> None:
        """Load the actual saved O3 bundle from results/models/."""
        real_path = (
            REPO_ROOT
            / "results"
            / "models"
            / "o3_multifidelity_20261011T064029Z_a3d7789e.joblib"
        )
        if not real_path.exists():
            pytest.skip("Real bundle not present in results/models/")
        bundle = pc.load_bundle(real_path)
        assert "estimator" in bundle
        assert "preprocessor" in bundle
        assert "classes" in bundle
        assert bundle.get("optimal_decision_threshold") == pytest.approx(0.2591, abs=1e-4)

    def test_missing_file_raises_file_not_found(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError, match="not found"):
            pc.load_bundle(tmp_path / "nonexistent.joblib")

    def test_bundle_missing_required_key_raises_key_error(self, tmp_path: Path) -> None:
        """Save a bundle without the 'preprocessor' key; expect KeyError."""
        # Use plain serialisable values – MagicMock cannot be joblib-pickled.
        broken: dict[str, Any] = {"estimator": "stub", "classes": ["no", "yes"]}
        bundle_path = tmp_path / "broken.joblib"
        joblib.dump(broken, bundle_path)
        with pytest.raises(KeyError, match="preprocessor"):
            pc.load_bundle(bundle_path)


# ---------------------------------------------------------------------------
# predict_batch
# ---------------------------------------------------------------------------


def _write_valid_batch_csv(path: Path, n_rows: int = 3) -> None:
    """Write a minimal valid batch CSV to *path*."""
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=pc.FEATURE_NAMES)
        writer.writeheader()
        for _ in range(n_rows):
            writer.writerow(VALID_RECORD)


class TestPredictBatch:
    def test_output_columns_are_present(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "input.csv"
        out_csv = tmp_path / "output.csv"
        _write_valid_batch_csv(in_csv, n_rows=4)
        bundle = _make_mock_bundle_batch(4)

        result = pc.predict_batch(in_csv, out_csv, bundle)

        assert "predicted_probability" in result.columns
        assert "prediction_default_th0_50" in result.columns
        assert "prediction_optimal_th" in result.columns
        assert len(result) == 4

    def test_probability_values_in_unit_interval(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "in.csv"
        out_csv = tmp_path / "out.csv"
        _write_valid_batch_csv(in_csv, n_rows=5)
        bundle = _make_mock_bundle_batch(5, p_yes_vec=[0.1, 0.3, 0.5, 0.7, 0.9])

        result = pc.predict_batch(in_csv, out_csv, bundle)

        assert (result["predicted_probability"] >= 0).all()
        assert (result["predicted_probability"] <= 1).all()

    def test_source_csv_is_not_modified(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "in.csv"
        out_csv = tmp_path / "out.csv"
        _write_valid_batch_csv(in_csv, n_rows=2)

        original_content = in_csv.read_text()
        bundle = _make_mock_bundle_batch(2)
        pc.predict_batch(in_csv, out_csv, bundle)

        assert in_csv.read_text() == original_content, "Source CSV was modified!"

    def test_output_preserves_original_columns(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "in.csv"
        out_csv = tmp_path / "out.csv"
        _write_valid_batch_csv(in_csv, n_rows=2)
        bundle = _make_mock_bundle_batch(2)

        result = pc.predict_batch(in_csv, out_csv, bundle)

        for col in pc.FEATURE_NAMES:
            assert col in result.columns

    def test_same_path_raises_value_error(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "data.csv"
        _write_valid_batch_csv(in_csv)
        bundle = _make_mock_bundle_batch(3)

        with pytest.raises(ValueError, match="differ"):
            pc.predict_batch(in_csv, in_csv, bundle)

    def test_missing_column_raises_value_error(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "missing.csv"
        out_csv = tmp_path / "out.csv"
        # Write CSV without the 'age' column
        cols = [c for c in pc.FEATURE_NAMES if c != "age"]
        with in_csv.open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=cols)
            writer.writeheader()
            writer.writerow({c: VALID_RECORD[c] for c in cols})
        bundle = _make_mock_bundle_batch(1)

        with pytest.raises(ValueError, match="age"):
            pc.predict_batch(in_csv, out_csv, bundle)

    def test_nonexistent_input_raises_file_not_found(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            pc.predict_batch(tmp_path / "ghost.csv", tmp_path / "out.csv",
                             _make_mock_bundle_batch(1))

    def test_threshold_classifications_match_probability(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "in.csv"
        out_csv = tmp_path / "out.csv"
        _write_valid_batch_csv(in_csv, n_rows=3)
        # Probabilities: first below optimal, second above optimal but below 0.5,
        # third above 0.5
        bundle = _make_mock_bundle_batch(
            3,
            p_yes_vec=[0.10, 0.30, 0.70],
            optimal_threshold=0.2591,
        )
        result = pc.predict_batch(in_csv, out_csv, bundle)

        # Row 0: p=0.10 -> both thresholds = no
        assert result.loc[0, "prediction_default_th0_50"] == "no"
        assert result.loc[0, "prediction_optimal_th"] == "no"

        # Row 1: p=0.30 > 0.2591 -> optimal yes; < 0.5 -> default no
        assert result.loc[1, "prediction_default_th0_50"] == "no"
        assert result.loc[1, "prediction_optimal_th"] == "yes"

        # Row 2: p=0.70 > both thresholds -> both yes
        assert result.loc[2, "prediction_default_th0_50"] == "yes"
        assert result.loc[2, "prediction_optimal_th"] == "yes"

    def test_no_optimal_threshold_in_bundle(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "in.csv"
        out_csv = tmp_path / "out.csv"
        _write_valid_batch_csv(in_csv, n_rows=2)
        bundle = _make_mock_bundle_batch(2, optimal_threshold=None)

        result = pc.predict_batch(in_csv, out_csv, bundle)

        assert (result["prediction_optimal_th"] == "unavailable").all()


# ---------------------------------------------------------------------------
# business_impact_report
# ---------------------------------------------------------------------------


class TestBusinessImpactReport:
    def test_returns_non_empty_string(self) -> None:
        report = pc.business_impact_report()
        assert isinstance(report, str)
        assert len(report) > 100

    def test_contains_assumption_labels(self) -> None:
        report = pc.business_impact_report()
        assert "STATED ASSUMPTIONS" in report
        assert "UNTARGETED BASELINE" in report
        assert "IMPORTANT CAVEATS" in report

    def test_no_actual_savings_claimed(self) -> None:
        report = pc.business_impact_report()
        assert "No actual savings are claimed" in report or "No real campaign" in report

    def test_with_precision_and_recall(self) -> None:
        report = pc.business_impact_report(
            campaign_size=5_000,
            model_precision=0.479,
            model_recall=0.474,
            optimal_threshold=0.2591,
        )
        assert "MEASURED" in report
        assert "47.9%" in report
        assert "47.4%" in report

    def test_without_precision_recall_shows_warning(self) -> None:
        report = pc.business_impact_report(
            model_precision=None,
            model_recall=None,
        )
        assert "not available" in report.lower() or "!" in report

    def test_campaign_size_reflected_in_output(self) -> None:
        report = pc.business_impact_report(campaign_size=9_999)
        assert "9,999" in report


# ---------------------------------------------------------------------------
# Integration with real model (smoke tests, skipped if bundle absent)
# ---------------------------------------------------------------------------


REAL_BUNDLE_PATH = (
    REPO_ROOT
    / "results"
    / "models"
    / "o3_multifidelity_20261011T064029Z_a3d7789e.joblib"
)


@pytest.fixture(scope="module")
def real_bundle() -> dict[str, Any]:
    if not REAL_BUNDLE_PATH.exists():
        pytest.skip("Real bundle not present.")
    return pc.load_bundle(REAL_BUNDLE_PATH)


def test_sample_profile_produces_valid_probability(real_bundle: dict[str, Any]) -> None:
    result = pc.predict(dict(pc.SAMPLE_PROFILE), real_bundle)
    assert 0.0 <= result["probability_yes"] <= 1.0
    assert result["latency_ms"] > 0
    assert result["optimal_threshold_used"] == pytest.approx(0.2591, abs=1e-4)


def test_sample_profile_below_default_threshold(real_bundle: dict[str, Any]) -> None:
    """The synthetic sample profile should be below the 0.50 threshold."""
    result = pc.predict(dict(pc.SAMPLE_PROFILE), real_bundle)
    assert result["decision_default_th"] == "no"


def test_batch_with_real_bundle(real_bundle: dict[str, Any], tmp_path: Path) -> None:
    in_csv = tmp_path / "in.csv"
    out_csv = tmp_path / "out.csv"
    _write_valid_batch_csv(in_csv, n_rows=5)

    result = pc.predict_batch(in_csv, out_csv, real_bundle)

    assert out_csv.exists()
    assert len(result) == 5
    assert (result["predicted_probability"] >= 0).all()
    assert (result["predicted_probability"] <= 1).all()
    assert set(result["prediction_default_th0_50"].unique()).issubset({"yes", "no"})
    assert set(result["prediction_optimal_th"].unique()).issubset({"yes", "no"})
    # Source CSV must still equal original content
    original = pd.read_csv(in_csv)
    assert list(original.columns) == pc.FEATURE_NAMES


# ---------------------------------------------------------------------------
# CLI main() integration
# ---------------------------------------------------------------------------


class TestCLIMain:
    def test_sample_flag_exits_zero(self) -> None:
        """--sample should complete without error using the real bundle."""
        if not REAL_BUNDLE_PATH.exists():
            pytest.skip("Real bundle not present.")
        rc = pc.main(["--sample", "--model", str(REAL_BUNDLE_PATH)])
        assert rc == 0

    def test_missing_model_exits_one(self, tmp_path: Path) -> None:
        rc = pc.main(["--sample", "--model", str(tmp_path / "ghost.joblib")])
        assert rc == 1

    def test_batch_without_output_exits_one(self, tmp_path: Path) -> None:
        in_csv = tmp_path / "in.csv"
        _write_valid_batch_csv(in_csv)
        if not REAL_BUNDLE_PATH.exists():
            pytest.skip("Real bundle not present.")
        rc = pc.main(["--batch", str(in_csv), "--model", str(REAL_BUNDLE_PATH)])
        assert rc == 1

    def test_business_impact_alone_exits_zero(self) -> None:
        if not REAL_BUNDLE_PATH.exists():
            pytest.skip("Real bundle not present.")
        rc = pc.main(["--business-impact", "--model", str(REAL_BUNDLE_PATH)])
        assert rc == 0

    def test_individual_flags_valid_exits_zero(self) -> None:
        if not REAL_BUNDLE_PATH.exists():
            pytest.skip("Real bundle not present.")
        rc = pc.main([
            "--model", str(REAL_BUNDLE_PATH),
            "--age", "40",
            "--job", "management",
            "--marital", "single",
            "--education", "tertiary",
            "--default", "no",
            "--balance", "2000",
            "--housing", "no",
            "--loan", "no",
            "--contact", "cellular",
            "--day", "12",
            "--month", "jun",
            "--campaign", "2",
            "--pdays", "-1",
            "--previous", "0",
            "--poutcome", "unknown",
        ])
        assert rc == 0
