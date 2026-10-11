"""Unit tests for classification, calibration, regret, and stability metrics."""

from __future__ import annotations

import numpy as np
import pytest

from src.metrics.calibration import expected_calibration_error
from src.metrics.classification import evaluate_classification
from src.metrics.regret import (
    calculate_search_regret,
    normalise_search_history,
    quality_under_budget,
    time_to_target,
)
from src.metrics.stability import selection_stability, set_selection_stability


def test_classification_metrics_standard_binary() -> None:
    y_true = ["no", "yes", "no", "yes", "no"]
    y_pred = ["no", "yes", "no", "no", "no"]
    # Probabilities for positive class 'yes'
    probs = np.array([0.1, 0.9, 0.2, 0.4, 0.05])

    res = evaluate_classification(
        y_true=y_true,
        y_pred=y_pred,
        y_score=probs,
        score_labels=["yes"],
        positive_label="yes",
    )

    # 4 correct out of 5: accuracy = 0.8
    assert res["accuracy"] == 0.8
    # TP = 1 (item 1), FP = 0, FN = 1 (item 3), TN = 3
    assert res["precision"] == 1.0
    assert res["recall"] == 0.5
    assert round(res["f1"], 4) == round(2 * 1.0 * 0.5 / (1.0 + 0.5), 4)
    assert res["roc_auc"] is not None
    assert res["roc_auc"] > 0.5
    assert res["pr_auc"] is not None
    assert res["pr_auc"] > 0.5
    assert res["pr_auc_status"] == "computed"
    assert res["confusion_matrix"] == [[3, 0], [1, 1]]


def test_classification_metrics_rejects_empty_or_mismatched() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        evaluate_classification(y_true=[], y_pred=[])

    with pytest.raises(ValueError, match="same number of samples"):
        evaluate_classification(y_true=["no", "yes"], y_pred=["no"])


def test_expected_calibration_error_calculation() -> None:
    # Perfect calibration: probabilities match true empirical rates
    y_true = ["no", "no", "yes", "yes"]
    # scores: 0.1, 0.1 -> 0% yes; 0.9, 0.9 -> 100% yes
    scores = np.array([0.05, 0.05, 0.95, 0.95])
    cal_scalar = expected_calibration_error(
        y_true=y_true,
        probabilities=scores,
        positive_label="yes",
        n_bins=10,
    )
    assert isinstance(cal_scalar, float)
    assert 0.0 <= cal_scalar <= 1.0
    assert abs(cal_scalar - 0.05) < 1e-4

    from src.metrics.calibration import compute_expected_calibration_error
    cal_res = compute_expected_calibration_error(
        y_true=y_true,
        probabilities=scores,
        positive_label="yes",
        n_bins=10,
    )
    assert isinstance(cal_res.expected_calibration_error, float)
    assert len(cal_res.bins) == 10


def test_search_regret_and_time_to_target() -> None:
    history = [
        {"trial": 1, "elapsed_seconds": 5.0, "score": 0.70},
        {"trial": 2, "elapsed_seconds": 15.0, "score": 0.75},
        {"trial": 3, "elapsed_seconds": 25.0, "score": 0.72},
        {"trial": 4, "elapsed_seconds": 40.0, "score": 0.80},
    ]
    regret = calculate_search_regret(history, objective="maximize", reference_score=0.85)
    assert regret.objective == "maximize"
    assert regret.reference_score == 0.85
    # Best so far: trial 1: 0.70 (regret 0.15), trial 2: 0.75 (regret 0.10), trial 3: 0.75 (regret 0.10), trial 4: 0.80 (regret 0.05)
    assert [round(p.regret, 2) for p in regret.points] == [0.15, 0.10, 0.10, 0.05]

    # Time to target 0.75
    ttt = time_to_target(history, target_score=0.75, objective="maximize")
    assert ttt.reached is True
    assert ttt.elapsed_seconds == 15.0
    assert ttt.trial == 2

    # Quality under budget at 20 seconds
    qub = quality_under_budget(history, budget_seconds=20.0, objective="maximize")
    assert qub.quality == 0.75


def test_selection_stability() -> None:
    # 4 runs selecting LightGBM, 1 run selecting XGBoost
    selections = ["lgbm", "lgbm", "lgbm", "xgb", "lgbm"]
    stab = selection_stability(selections)
    assert stab.n_runs == 5
    assert stab.modal_selection == "lgbm"
    assert stab.modal_frequency == 0.8
    # Pairwise agreement: Total pairs = 10. Pairs of (lgbm, lgbm) = 6. 6/10 = 0.6
    assert stab.pairwise_agreement == 0.6
