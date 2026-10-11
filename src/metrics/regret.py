"""Experiment-oriented quality, time-to-target, and search-regret interfaces.

For a maximisation objective, cumulative search regret after trial ``t`` is
``max(0, reference_score - best_score_seen_through_t)``.  For minimisation it
is ``max(0, best_score_seen_through_t - reference_score)``.  A supplied
``reference_score`` can represent an external oracle/reference run.  If it is
omitted, the best point within the supplied history is used as a *hindsight*
reference; that is useful for within-run diagnostics but is not a claim about
the globally optimal model.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping, Sequence
from typing import Any, Literal

import math


Objective = Literal["maximize", "minimize"]


def _json_value(value: Any) -> Any:
    try:
        import numpy as np

        if isinstance(value, np.generic):
            return value.item()
    except ImportError:  # pragma: no cover - NumPy is a project dependency
        pass
    return value


@dataclass(frozen=True)
class SearchPoint:
    """A single completed search trial, recorded in elapsed-time order."""

    trial: int
    elapsed_seconds: float
    score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "trial": self.trial,
            "elapsed_seconds": self.elapsed_seconds,
            "score": self.score,
        }


@dataclass(frozen=True)
class SearchRegretPoint:
    """Best-so-far quality and regret after one completed trial."""

    trial: int
    elapsed_seconds: float
    score: float
    best_score: float
    regret: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "trial": self.trial,
            "elapsed_seconds": self.elapsed_seconds,
            "score": self.score,
            "best_score": self.best_score,
            "regret": self.regret,
        }


@dataclass(frozen=True)
class SearchRegretResult:
    """Serializable regret trajectory for one recorded model-search run."""

    objective: Objective
    reference_score: float
    reference_source: str
    points: tuple[SearchRegretPoint, ...]

    @property
    def final_regret(self) -> float | None:
        return self.points[-1].regret if self.points else None

    @property
    def best_score(self) -> float | None:
        return self.points[-1].best_score if self.points else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "objective": self.objective,
            "reference_score": self.reference_score,
            "reference_source": self.reference_source,
            "best_score": self.best_score,
            "final_regret": self.final_regret,
            "points": [point.to_dict() for point in self.points],
            "definition": (
                "max(0, reference_score - best_score_so_far)"
                if self.objective == "maximize"
                else "max(0, best_score_so_far - reference_score)"
            ),
        }


@dataclass(frozen=True)
class QualityUnderBudgetResult:
    """Best observed quality among trials completed within a time budget."""

    budget_seconds: float
    objective: Objective
    quality: float | None
    selected_trial: int | None
    elapsed_seconds: float | None
    trials_considered: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "budget_seconds": self.budget_seconds,
            "objective": self.objective,
            "quality": self.quality,
            "selected_trial": self.selected_trial,
            "elapsed_seconds": self.elapsed_seconds,
            "trials_considered": self.trials_considered,
        }


@dataclass(frozen=True)
class TimeToTargetResult:
    """The first completed trial to meet a quality target, if one exists."""

    target_score: float
    objective: Objective
    reached: bool
    elapsed_seconds: float | None
    trial: int | None
    score: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_score": self.target_score,
            "objective": self.objective,
            "reached": self.reached,
            "elapsed_seconds": self.elapsed_seconds,
            "trial": self.trial,
            "score": self.score,
        }


def _validate_objective(objective: str) -> Objective:
    if objective not in {"maximize", "minimize"}:
        raise ValueError("objective must be either 'maximize' or 'minimize'.")
    return objective  # type: ignore[return-value]


def _record_value(record: Any, key: str, alternatives: Sequence[str]) -> Any:
    if isinstance(record, Mapping):
        for candidate in (key, *alternatives):
            if candidate in record:
                return record[candidate]
        raise ValueError(f"Search-history record is missing required '{key}' value.")
    if hasattr(record, key):
        return getattr(record, key)
    for candidate in alternatives:
        if hasattr(record, candidate):
            return getattr(record, candidate)
    raise ValueError(f"Search-history record is missing required '{key}' value.")


def normalise_search_history(
    history: Sequence[Any],
    *,
    score_key: str = "score",
    time_key: str = "elapsed_seconds",
) -> tuple[SearchPoint, ...]:
    """Validate a history of mapping/object records and normalise its fields.

    Accepted compatibility aliases are ``validation_score`` for score and
    ``time_seconds``/``runtime_seconds`` for elapsed time.  Records must be in
    nondecreasing elapsed-time order so plots and regret curves retain their
    experimental meaning.
    """

    points: list[SearchPoint] = []
    previous_time = -math.inf
    for index, record in enumerate(history, start=1):
        raw_score = _record_value(record, score_key, ("validation_score", "metric"))
        raw_time = _record_value(
            record,
            time_key,
            ("time_seconds", "runtime_seconds", "elapsed_time"),
        )
        try:
            score = float(raw_score)
            elapsed_seconds = float(raw_time)
        except (TypeError, ValueError) as exc:
            raise ValueError("Search-history score and elapsed time must be numeric.") from exc
        if not math.isfinite(score):
            raise ValueError("Search-history scores must be finite.")
        if not math.isfinite(elapsed_seconds) or elapsed_seconds < 0:
            raise ValueError("Search-history elapsed times must be finite and non-negative.")
        if elapsed_seconds < previous_time:
            raise ValueError("Search-history records must be ordered by elapsed time.")
        trial = index
        if isinstance(record, Mapping) and "trial" in record:
            trial = int(record["trial"])
        elif hasattr(record, "trial"):
            trial = int(record.trial)
        points.append(SearchPoint(trial=trial, elapsed_seconds=elapsed_seconds, score=score))
        previous_time = elapsed_seconds
    return tuple(points)


def search_regret(
    history: Sequence[Any],
    *,
    reference_score: float | None = None,
    objective: Objective = "maximize",
    score_key: str = "score",
    time_key: str = "elapsed_seconds",
) -> SearchRegretResult:
    """Calculate cumulative best-so-far regret for a recorded search history."""

    resolved_objective = _validate_objective(objective)
    points = normalise_search_history(history, score_key=score_key, time_key=time_key)
    if not points:
        raise ValueError("Search regret requires at least one completed trial.")

    if reference_score is None:
        resolved_reference = (
            max(point.score for point in points)
            if resolved_objective == "maximize"
            else min(point.score for point in points)
        )
        reference_source = "hindsight_best_in_supplied_history"
    else:
        resolved_reference = float(reference_score)
        if not math.isfinite(resolved_reference):
            raise ValueError("reference_score must be finite.")
        reference_source = "provided_reference"

    best_score = -math.inf if resolved_objective == "maximize" else math.inf
    regret_points: list[SearchRegretPoint] = []
    for point in points:
        if resolved_objective == "maximize":
            best_score = max(best_score, point.score)
            regret = max(0.0, resolved_reference - best_score)
        else:
            best_score = min(best_score, point.score)
            regret = max(0.0, best_score - resolved_reference)
        regret_points.append(
            SearchRegretPoint(
                trial=point.trial,
                elapsed_seconds=point.elapsed_seconds,
                score=point.score,
                best_score=float(best_score),
                regret=float(regret),
            )
        )

    return SearchRegretResult(
        objective=resolved_objective,
        reference_score=float(resolved_reference),
        reference_source=reference_source,
        points=tuple(regret_points),
    )


def quality_under_budget(
    history: Sequence[Any],
    budget_seconds: float,
    *,
    objective: Objective = "maximize",
    score_key: str = "score",
    time_key: str = "elapsed_seconds",
) -> QualityUnderBudgetResult:
    """Return the best completed trial at or before the supplied time budget."""

    resolved_objective = _validate_objective(objective)
    try:
        budget = float(budget_seconds)
    except (TypeError, ValueError) as exc:
        raise ValueError("budget_seconds must be a finite non-negative number.") from exc
    if not math.isfinite(budget) or budget < 0:
        raise ValueError("budget_seconds must be a finite non-negative number.")

    eligible = [
        point
        for point in normalise_search_history(history, score_key=score_key, time_key=time_key)
        if point.elapsed_seconds <= budget
    ]
    if not eligible:
        return QualityUnderBudgetResult(
            budget_seconds=budget,
            objective=resolved_objective,
            quality=None,
            selected_trial=None,
            elapsed_seconds=None,
            trials_considered=0,
        )
    selected = (
        max(eligible, key=lambda point: point.score)
        if resolved_objective == "maximize"
        else min(eligible, key=lambda point: point.score)
    )
    return QualityUnderBudgetResult(
        budget_seconds=budget,
        objective=resolved_objective,
        quality=selected.score,
        selected_trial=selected.trial,
        elapsed_seconds=selected.elapsed_seconds,
        trials_considered=len(eligible),
    )


def time_to_target(
    history: Sequence[Any],
    target_score: float,
    *,
    objective: Objective = "maximize",
    score_key: str = "score",
    time_key: str = "elapsed_seconds",
) -> TimeToTargetResult:
    """Return the first trial to meet a target score, or explicit non-attainment."""

    resolved_objective = _validate_objective(objective)
    try:
        target = float(target_score)
    except (TypeError, ValueError) as exc:
        raise ValueError("target_score must be finite.") from exc
    if not math.isfinite(target):
        raise ValueError("target_score must be finite.")

    for point in normalise_search_history(history, score_key=score_key, time_key=time_key):
        reached = (
            point.score >= target
            if resolved_objective == "maximize"
            else point.score <= target
        )
        if reached:
            return TimeToTargetResult(
                target_score=target,
                objective=resolved_objective,
                reached=True,
                elapsed_seconds=point.elapsed_seconds,
                trial=point.trial,
                score=point.score,
            )
    return TimeToTargetResult(
        target_score=target,
        objective=resolved_objective,
        reached=False,
        elapsed_seconds=None,
        trial=None,
        score=None,
    )


calculate_search_regret = search_regret

