"""Successive Halving Multi-Fidelity Optimizer with Budget Awareness and Early Stopping.

Implements the core O3 multi-fidelity optimization algorithm:
1. Allocates increasing training data subsets (fidelity) to candidate models.
2. Promotes the top 1/eta candidates to the next fidelity rung while terminating
   underperforming candidates early (Early Stopping).
3. Strictly respects the total wall-clock time budget, halting search when depleted.
4. Operates solely on training and validation splits to prevent test leakage.
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any, Callable, Mapping, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.experiments.telemetry import TelemetryTracker
from src.metrics.classification import evaluate_classification
from src.metrics.calibration import compute_expected_calibration_error
from src.optimization.interfaces import (
    CandidateEvaluation,
    SearchBudget,
    SearchController,
    SearchResult,
)
from src.optimization.space import (
    CandidateConfig,
    create_estimator_from_config,
    sample_candidate_configs,
)

logger = logging.getLogger("optimization.successive_halving")


class SuccessiveHalvingController:
    """Multi-fidelity Successive Halving optimizer with early stopping and budget control."""

    def __init__(
        self,
        X_train: Any,
        y_train: Any,
        X_val: Any,
        y_val: Any,
        *,
        min_fidelity: float = 0.125,
        max_fidelity: float = 1.0,
        growth_factor: float = 2.0,
        n_initial_candidates: int = 16,
        estimator_list: Sequence[str] = ("rf", "extra_tree", "lrl1", "lrl2"),
        metric: str = "roc_auc",
        random_state: int = 42,
        n_jobs: int = 1,
        early_stopping: bool = True,
        min_finalists: int = 1,
        progress_callback: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> None:
        if not 0.0 < min_fidelity <= max_fidelity <= 1.0:
            raise ValueError("Fidelities must satisfy 0 < min_fidelity <= max_fidelity <= 1.0")
        if growth_factor <= 1.0:
            raise ValueError("growth_factor must be strictly greater than 1.0")
        if n_initial_candidates < 1:
            raise ValueError("n_initial_candidates must be >= 1")
        if min_finalists < 1:
            raise ValueError("min_finalists must be >= 1")

        self.X_train = X_train
        self.y_train = y_train
        self.X_val = X_val
        self.y_val = y_val

        self.min_fidelity = min_fidelity
        self.max_fidelity = max_fidelity
        self.growth_factor = growth_factor
        self.n_initial_candidates = n_initial_candidates
        self.estimator_list = tuple(estimator_list)
        self.metric = metric
        self.random_state = random_state
        self.n_jobs = n_jobs
        self.early_stopping = early_stopping
        self.min_finalists = int(min_finalists)
        self.progress_callback = progress_callback
        if not isinstance(n_jobs, int) or n_jobs == 0:
            raise ValueError("n_jobs must be a non-zero integer.")

        self.candidate_configs: list[CandidateConfig] = []
        self.evaluation_history: list[CandidateEvaluation] = []
        self.fitted_models: dict[str, Any] = {}

    def _generate_fidelities(self) -> list[float]:
        """Compute the sequence of fidelity rungs from min_fidelity up to max_fidelity."""
        fidelities = []
        current = self.min_fidelity
        while current <= self.max_fidelity + 1e-9:
            fidelities.append(round(min(current, self.max_fidelity), 4))
            current *= self.growth_factor
        if fidelities[-1] < self.max_fidelity - 1e-9:
            fidelities.append(self.max_fidelity)
        return sorted(list(dict.fromkeys(fidelities)))

    def _subsample_training_data(
        self,
        fidelity: float,
        rung_seed: int,
    ) -> tuple[Any, Any]:
        """Deterministically subsample training data stratified by target labels."""
        if math.isclose(fidelity, 1.0, abs_tol=1e-5):
            return self.X_train, self.y_train

        n_total = len(self.y_train)
        n_sub = max(20, int(n_total * fidelity))

        if isinstance(self.y_train, pd.Series):
            y_arr = self.y_train.values
        else:
            y_arr = np.asarray(self.y_train)

        indices = np.arange(n_total)
        try:
            sub_indices, _ = train_test_split(
                indices,
                train_size=n_sub,
                random_state=rung_seed,
                stratify=y_arr,
            )
        except ValueError:
            # Fallback for small or single-instance subsets
            sub_indices, _ = train_test_split(
                indices,
                train_size=n_sub,
                random_state=rung_seed,
            )

        if hasattr(self.X_train, "iloc"):
            X_sub = self.X_train.iloc[sub_indices]
        elif hasattr(self.X_train, "__getitem__"):
            X_sub = self.X_train[sub_indices]
        else:
            X_sub = np.asarray(self.X_train)[sub_indices]

        if hasattr(self.y_train, "iloc"):
            y_sub = self.y_train.iloc[sub_indices]
        else:
            y_sub = y_arr[sub_indices]

        return X_sub, y_sub

    def _evaluate_candidate(
        self,
        candidate: CandidateConfig,
        fidelity: float,
        rung_seed: int,
    ) -> CandidateEvaluation:
        """Fit a candidate on the subsampled fidelity data and score on validation set."""
        X_sub, y_sub = self._subsample_training_data(fidelity, rung_seed)
        estimator = create_estimator_from_config(candidate, n_jobs=self.n_jobs)

        tracker = TelemetryTracker(sample_interval_seconds=0.1)
        tracker.start()
        start_time = time.perf_counter()

        score: Optional[float] = None
        pr_auc: Optional[float] = None
        f1_score: Optional[float] = None
        calibration_error: Optional[float] = None
        error_msg: Optional[str] = None

        try:
            estimator.fit(X_sub, y_sub)
            elapsed_train = time.perf_counter() - start_time

            # Inference on validation set
            y_pred = estimator.predict(self.X_val)
            y_probs = estimator.predict_proba(self.X_val) if hasattr(estimator, "predict_proba") else None
            classes = estimator.classes_.tolist() if hasattr(estimator, "classes_") else None

            unique_vals = list(pd.unique(self.y_val)) if hasattr(self.y_val, "unique") else list(set(self.y_val))
            pos_label = "yes" if "yes" in unique_vals else (1 if 1 in unique_vals else unique_vals[-1])

            metrics = evaluate_classification(
                y_true=self.y_val,
                y_pred=y_pred,
                y_score=y_probs,
                score_labels=classes,
                positive_label=pos_label,
            )

            score = metrics.get(self.metric)
            pr_auc = metrics.get("pr_auc")
            f1_score = metrics.get("f1")
            if y_probs is not None and classes is not None and pos_label in classes:
                calibration_error = compute_expected_calibration_error(
                    self.y_val,
                    y_probs[:, classes.index(pos_label)],
                    positive_label=pos_label,
                    n_bins=10,
                ).expected_calibration_error
            self.fitted_models[candidate.candidate_id] = estimator

        except Exception as exc:
            logger.warning("Candidate %s failed during evaluation: %s", candidate.candidate_id, exc)
            elapsed_train = time.perf_counter() - start_time
            error_msg = str(exc)
        finally:
            telemetry = tracker.stop()

        resource_data = {
            "wall_clock_seconds": round(telemetry.wall_clock_seconds, 4),
            "mean_cpu_percent": round(telemetry.mean_cpu_percent, 2),
            "peak_memory_mb": round(telemetry.peak_memory_mb, 2),
            "samples_evaluated": len(y_sub),
            "error": error_msg,
            "pr_auc": pr_auc,
            "f1": f1_score,
            "ece": calibration_error,
            "estimator_name": candidate.estimator_name,
            "hyperparameters": candidate.hyperparameters,
            "energy": telemetry.energy.to_dict(),
        }

        return CandidateEvaluation(
            candidate_id=candidate.candidate_id,
            fidelity={"training_fraction": fidelity, "n_samples": len(y_sub)},
            validation_score=score,
            elapsed_seconds=round(time.perf_counter() - start_time, 4),
            resource_measurements=resource_data,
        )

    def run(self, budget: SearchBudget) -> SearchResult:
        """Execute Successive Halving search under the declared resource budget."""
        start_wall = time.perf_counter()
        time_limit = budget.wall_clock_seconds

        # 1. Generate initial candidates
        self.candidate_configs = sample_candidate_configs(
            n_candidates=self.n_initial_candidates,
            estimator_list=self.estimator_list,
            random_state=self.random_state,
        )
        active_candidates = list(self.candidate_configs)
        fidelities = self._generate_fidelities()

        self.evaluation_history.clear()
        best_candidate_id: Optional[str] = None
        best_score = -float("inf")
        early_stopped_count = 0
        completed_full_fidelity = 0

        logger.info(
            "Starting Successive Halving: %d candidates across rungs %s with budget %.1fs",
            len(active_candidates),
            fidelities,
            time_limit,
        )

        for rung_idx, fidelity in enumerate(fidelities):
            elapsed_so_far = time.perf_counter() - start_wall
            if elapsed_so_far >= time_limit:
                logger.info("Time budget reached before rung %.3f (elapsed %.2fs)", fidelity, elapsed_so_far)
                break

            logger.info(
                "--- Rung %d: Fidelity %.3f with %d candidates ---",
                rung_idx + 1,
                fidelity,
                len(active_candidates),
            )

            rung_evaluations: list[tuple[CandidateConfig, CandidateEvaluation]] = []

            for cand in active_candidates:
                elapsed_now = time.perf_counter() - start_wall
                if elapsed_now >= time_limit:
                    logger.info("Budget exhausted during rung %.3f. Stopping early.", fidelity)
                    break

                eval_record = self._evaluate_candidate(
                    candidate=cand,
                    fidelity=fidelity,
                    rung_seed=self.random_state + rung_idx * 100,
                )
                self.evaluation_history.append(eval_record)
                rung_evaluations.append((cand, eval_record))

                if eval_record.validation_score is not None and eval_record.validation_score > best_score:
                    best_score = eval_record.validation_score
                    best_candidate_id = cand.candidate_id

                if self.progress_callback is not None:
                    elapsed_cb = time.perf_counter() - start_wall
                    try:
                        self.progress_callback(
                            {
                                "current_candidate": cand.candidate_id,
                                "completed_candidates": len(self.evaluation_history),
                                "current_rung": rung_idx + 1,
                                "completed_rungs": rung_idx,
                                "current_best_score": None if best_score == -float("inf") else round(float(best_score), 5),
                                "elapsed_seconds": round(elapsed_cb, 2),
                                "remaining_budget_seconds": round(max(0.0, time_limit - elapsed_cb), 2),
                                "early_stopped_candidates": early_stopped_count,
                                "fidelity": fidelity,
                            }
                        )
                    except Exception:
                        pass

            if not rung_evaluations:
                break

            # Filter valid evaluations
            valid_evals = [
                (c, ev) for c, ev in rung_evaluations if ev.validation_score is not None
            ]
            if not valid_evals:
                logger.warning("No successful evaluations in rung %.3f", fidelity)
                break

            # Deterministic sorting: sort by score descending, then candidate_id ascending
            valid_evals.sort(
                key=lambda item: (-(item[1].validation_score or -float("inf")), item[0].candidate_id)
            )

            # Final-rung evaluations are all full-fidelity evidence and must
            # remain eligible for Pareto selection.  Promotion/pruning applies
            # only when another rung exists.
            if rung_idx == len(fidelities) - 1:
                promoted_items = valid_evals
                stopped_items: list[tuple[CandidateConfig, CandidateEvaluation]] = []
                for _, ev in promoted_items:
                    ev.resource_measurements["status"] = "COMPLETED"
                    completed_full_fidelity += 1
                active_candidates = []
            else:
                if self.early_stopping:
                    halved = max(1, int(math.floor(len(valid_evals) / self.growth_factor)))
                    n_promoted = max(halved, min(self.min_finalists, len(valid_evals)))
                else:
                    n_promoted = len(valid_evals)
                promoted_items = valid_evals[:n_promoted]
                stopped_items = valid_evals[n_promoted:]
                for _, ev in promoted_items:
                    ev.resource_measurements["status"] = "PROMOTED"
                for _, ev in stopped_items:
                    ev.resource_measurements["status"] = "STOPPED_EARLY"
                early_stopped_count += len(stopped_items)
                active_candidates = [c for c, _ in promoted_items]

            if self.progress_callback is not None:
                elapsed_cb = time.perf_counter() - start_wall
                try:
                    self.progress_callback(
                        {
                            "current_candidate": None,
                            "completed_candidates": len(self.evaluation_history),
                            "current_rung": rung_idx + 1,
                            "completed_rungs": rung_idx + 1,
                            "current_best_score": None if best_score == -float("inf") else round(float(best_score), 5),
                            "elapsed_seconds": round(elapsed_cb, 2),
                            "remaining_budget_seconds": round(max(0.0, time_limit - elapsed_cb), 2),
                            "early_stopped_candidates": early_stopped_count,
                            "fidelity": fidelity,
                        }
                    )
                except Exception:
                    pass

            logger.info(
                "Rung completed: Promoted %d candidates, Stopped early %d candidates",
                len(promoted_items),
                len(stopped_items),
            )

            if len(active_candidates) <= 1 and rung_idx >= len(fidelities) - 1:
                break

        total_elapsed = time.perf_counter() - start_wall
        budget_exceeded = total_elapsed > time_limit + 1e-9
        consumed = {
            "wall_clock_seconds": round(total_elapsed, 4),
            "budget_limit_seconds": time_limit,
            "total_evaluations": len(self.evaluation_history),
            "completed_rungs": rung_idx + 1 if "rung_idx" in locals() else 0,
            "budget_exceeded": budget_exceeded,
        }

        completed = [
            evaluation
            for evaluation in self.evaluation_history
            if math.isclose(
                float(evaluation.fidelity.get("training_fraction", 0.0)),
                self.max_fidelity,
                abs_tol=1e-9,
            )
            and evaluation.resource_measurements.get("status") == "COMPLETED"
            and evaluation.validation_score is not None
        ]
        completed.sort(key=lambda evaluation: (-(evaluation.validation_score or -float("inf")), evaluation.candidate_id))
        completed_ids = tuple(evaluation.candidate_id for evaluation in completed)
        status = (
            "budget_exceeded"
            if budget_exceeded
            else ("completed" if completed_ids else "incomplete_no_full_fidelity_candidate")
        )
        return SearchResult(
            selected_candidate_id=(completed_ids[0] if completed_ids and not budget_exceeded else None),
            evaluations=tuple(self.evaluation_history),
            budget_consumed=consumed,
            final_fidelity=self.max_fidelity,
            completed_candidate_ids=completed_ids,
            status=status,
        )
