"""Tests for demographic and operational condition-wise performance slices."""

import numpy as np
import pandas as pd
import pytest

from src.metrics.slices import evaluate_condition_slices


def test_evaluate_condition_slices():
    df = pd.DataFrame({
        "age": [25, 35, 55, 60, 22, 45],
        "marital": ["single", "married", "married", "divorced", "single", "married"],
        "contact": ["cellular", "cellular", "telephone", "cellular", "cellular", "telephone"],
        "housing": ["yes", "no", "yes", "no", "yes", "no"],
        "poutcome": ["unknown", "failure", "success", "unknown", "success", "unknown"],
    })
    y_true = ["no", "no", "yes", "no", "yes", "no"]
    y_proba = [0.1, 0.2, 0.8, 0.3, 0.7, 0.4]

    slices = evaluate_condition_slices(df, y_true, y_proba, threshold=0.5, positive_label="yes")

    assert "age_bracket" in slices
    assert "marital_status" in slices
    assert "contact_type" in slices

    # Check age brackets
    age_groups = {item["subgroup"]: item for item in slices["age_bracket"]}
    assert "<30 years" in age_groups
    assert age_groups["<30 years"]["sample_count"] == 2
    assert age_groups["<30 years"]["positive_count"] == 1
