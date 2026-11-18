"""Search space definition and candidate generation for multi-fidelity AutoML.

Provides reproducible candidate hyperparameter configurations across supported
classification estimator families (Random Forest, Extra Trees, Logistic Regression,
LightGBM, XGBoost) with deterministic parameter sampling.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence
import numpy as np

from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression


@dataclass(frozen=True)
class CandidateConfig:
    """A reproducible hyperparameter candidate for multi-fidelity evaluation."""

    candidate_id: str
    estimator_name: str
    hyperparameters: dict[str, Any]
    random_state: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "estimator_name": self.estimator_name,
            "hyperparameters": dict(self.hyperparameters),
            "random_state": self.random_state,
        }


def create_estimator_from_config(config: CandidateConfig, n_jobs: int = 1) -> Any:
    """Instantiate a scikit-learn compatible classifier from a CandidateConfig."""
    name = config.estimator_name
    params = dict(config.hyperparameters)
    seed = config.random_state

    if name in {"rf", "random_forest"}:
        return RandomForestClassifier(
            random_state=seed,
            n_jobs=n_jobs,
            **params,
        )
    if name in {"extra_tree", "extra_trees", "et"}:
        return ExtraTreesClassifier(
            random_state=seed,
            n_jobs=n_jobs,
            **params,
        )
    if name in {"lrl1", "logistic_regression_l1"}:
        return LogisticRegression(
            penalty="l1",
            solver="saga",
            random_state=seed,
            n_jobs=n_jobs,
            max_iter=params.get("max_iter", 500),
            C=params.get("C", 1.0),
        )
    if name in {"lrl2", "logistic_regression_l2"}:
        return LogisticRegression(
            penalty="l2",
            solver="lbfgs",
            random_state=seed,
            n_jobs=n_jobs,
            max_iter=params.get("max_iter", 500),
            C=params.get("C", 1.0),
        )
    if name in {"lgbm", "lightgbm"}:
        try:
            from lightgbm import LGBMClassifier

            return LGBMClassifier(
                random_state=seed,
                n_jobs=n_jobs,
                verbose=-1,
                **params,
            )
        except ImportError:
            raise RuntimeError(
                "lightgbm is required for an lgbm candidate but is not installed; "
                "choose another estimator family or install the optional dependency."
            ) from None
    if name in {"xgb", "xgboost"}:
        try:
            from xgboost import XGBClassifier

            return XGBClassifier(
                random_state=seed,
                n_jobs=n_jobs,
                eval_metric="logloss",
                **params,
            )
        except ImportError:
            raise RuntimeError(
                "xgboost is required for an xgb candidate but is not installed; "
                "choose another estimator family or install the optional dependency."
            ) from None

    raise ValueError(f"Unsupported estimator family: {name}")


def sample_candidate_configs(
    n_candidates: int,
    *,
    estimator_list: Sequence[str] = ("rf", "extra_tree", "lrl1", "lrl2"),
    random_state: int = 42,
) -> list[CandidateConfig]:
    """Sample reproducible candidate configurations across candidate estimator families."""
    rng = np.random.default_rng(random_state)
    candidates: list[CandidateConfig] = []

    for idx in range(1, n_candidates + 1):
        estimator_name = str(estimator_list[(idx - 1) % len(estimator_list)])
        candidate_seed = int(rng.integers(1, 100000))
        params: dict[str, Any] = {}

        if estimator_name in {"rf", "random_forest"}:
            params = {
                "n_estimators": int(rng.choice([30, 50, 75, 100, 150])),
                "max_depth": None if rng.random() > 0.6 else int(rng.integers(5, 25)),
                "min_samples_split": int(rng.choice([2, 5, 10])),
                "min_samples_leaf": int(rng.choice([1, 2, 4])),
                "max_features": float(rng.choice([0.2, 0.3, 0.4, 0.5, 0.7])),
                "criterion": str(rng.choice(["gini", "entropy"])),
            }
        elif estimator_name in {"extra_tree", "extra_trees", "et"}:
            params = {
                "n_estimators": int(rng.choice([30, 50, 75, 100, 150])),
                "max_depth": None if rng.random() > 0.6 else int(rng.integers(5, 25)),
                "min_samples_split": int(rng.choice([2, 5, 10])),
                "min_samples_leaf": int(rng.choice([1, 2, 4])),
                "max_features": float(rng.choice([0.2, 0.3, 0.4, 0.5, 0.7])),
                "criterion": str(rng.choice(["gini", "entropy"])),
            }
        elif estimator_name in {"lrl1", "logistic_regression_l1"}:
            params = {
                "C": float(10 ** rng.uniform(-3, 2)),
                "max_iter": 400,
            }
        elif estimator_name in {"lrl2", "logistic_regression_l2"}:
            params = {
                "C": float(10 ** rng.uniform(-3, 2)),
                "max_iter": 400,
            }
        elif estimator_name in {"lgbm", "lightgbm"}:
            params = {
                "n_estimators": int(rng.choice([30, 50, 80, 120])),
                "num_leaves": int(rng.choice([15, 31, 63])),
                "learning_rate": float(10 ** rng.uniform(-2, -0.5)),
                "subsample": float(rng.uniform(0.6, 1.0)),
            }
        elif estimator_name in {"xgb", "xgboost"}:
            params = {
                "n_estimators": int(rng.choice([30, 50, 80, 120])),
                "max_depth": int(rng.choice([3, 5, 7, 9])),
                "learning_rate": float(10 ** rng.uniform(-2, -0.5)),
                "subsample": float(rng.uniform(0.6, 1.0)),
            }

        cand_id = f"cand_{idx:03d}_{estimator_name}"
        candidates.append(
            CandidateConfig(
                candidate_id=cand_id,
                estimator_name=estimator_name,
                hyperparameters=params,
                random_state=candidate_seed,
            )
        )

    return candidates
