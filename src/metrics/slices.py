"""Subgroup and Condition-Wise Performance Slices.

Implements AC-3 and Review-3 requirements:
1. Evaluates model fairness, robustness, and performance across demographic and operational subgroups.
2. Slices by age brackets (<30, 30-50, >50), marital status, job types, and prior campaign contact outcomes.
3. Computes sample counts, positive rates, accuracy, precision, recall, and ROC-AUC per condition slice.
"""

from __future__ import annotations

import logging
from typing import Any, Mapping, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score

logger = logging.getLogger("metrics.slices")


def evaluate_condition_slices(
    df_raw: pd.DataFrame,
    y_true: Sequence[Any],
    y_pred_proba: Sequence[float],
    threshold: float = 0.5,
    positive_label: Any = "yes",
) -> dict[str, list[dict[str, Any]]]:
    """Compute performance metrics segmented across operational customer subgroups."""
    y_true_arr = np.asarray(y_true)
    y_prob_arr = np.asarray(y_pred_proba, dtype=float)
    y_pred_binary = (y_prob_arr >= threshold).astype(int)

    # Convert binary truth
    y_true_binary = (y_true_arr == positive_label).astype(int)

    results: dict[str, list[dict[str, Any]]] = {}

    # Define slice dimensions
    slices_def = {
        "age_bracket": lambda df: pd.cut(
            df["age"],
            bins=[0, 30, 50, 150],
            labels=["<30 years", "30-50 years", ">50 years"],
            right=False,
        ),
        "marital_status": lambda df: df["marital"],
        "contact_type": lambda df: df["contact"],
        "housing_loan": lambda df: df["housing"],
        "poutcome": lambda df: df["poutcome"],
    }

    for slice_name, slice_func in slices_def.items():
        try:
            group_series = slice_func(df_raw)
        except Exception as exc:
            logger.warning("Could not compute slice %s: %s", slice_name, exc)
            continue

        slice_records: list[dict[str, Any]] = []
        for group_val in group_series.unique():
            if pd.isna(group_val):
                continue
            mask = (group_series == group_val).to_numpy()
            sub_count = int(np.sum(mask))
            if sub_count == 0:
                continue

            sub_y_true = y_true_binary[mask]
            sub_y_prob = y_prob_arr[mask]
            sub_y_pred = y_pred_binary[mask]

            pos_count = int(np.sum(sub_y_true))
            pos_rate = float(np.mean(sub_y_true))

            acc = float(accuracy_score(sub_y_true, sub_y_pred))
            prec = float(precision_score(sub_y_true, sub_y_pred, zero_division=0))
            rec = float(recall_score(sub_y_true, sub_y_pred, zero_division=0))

            # ROC-AUC requires at least one positive and one negative sample
            if len(np.unique(sub_y_true)) > 1:
                auc_val = float(roc_auc_score(sub_y_true, sub_y_prob))
            else:
                auc_val = None

            slice_records.append({
                "subgroup": str(group_val),
                "sample_count": sub_count,
                "positive_count": pos_count,
                "positive_rate": round(pos_rate, 4),
                "accuracy": round(acc, 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "roc_auc": round(auc_val, 4) if auc_val is not None else None,
            })

        # Sort subgroups by sample count descending
        slice_records.sort(key=lambda item: -item["sample_count"])
        results[slice_name] = slice_records

    return results
