"""Deliberately unimplemented contracts for the planned O3 extension.

O2 must remain a stable reference. These types provide a narrow seam for a
future multi-fidelity controller without adding early stopping or budget-aware
selection to the current baseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, Sequence


@dataclass(frozen=True)
class SearchBudget:
    wall_clock_seconds: float
    max_trials: int | None = None
    energy_budget_joules: float | None = None


@dataclass(frozen=True)
class CandidateEvaluation:
    candidate_id: str
    fidelity: Mapping[str, Any]
    validation_score: float | None
    elapsed_seconds: float
    resource_measurements: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SearchResult:
    selected_candidate_id: str | None
    evaluations: Sequence[CandidateEvaluation]
    budget_consumed: Mapping[str, Any]


class SearchController(Protocol):
    """Contract for a future O3 implementation; no implementation exists yet."""

    def run(self, budget: SearchBudget) -> SearchResult:
        """Evaluate candidates under a declared resource budget."""
