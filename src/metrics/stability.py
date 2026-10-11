"""Selection-stability metrics for repeated AutoML experiments.

``selection_stability`` measures agreement between independent repeated runs:
it is the probability that two distinct runs selected the same final model.
The returned modal frequency is also useful when communicating the dominant
selection.  A single run has no pairwise comparison, so its agreement score is
reported as ``None`` rather than being presented as evidence of stability.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from typing import Any, Iterable, Sequence


def _serializable_selection(value: Any) -> Any:
    try:
        import numpy as np

        if isinstance(value, np.generic):
            return value.item()
    except ImportError:  # pragma: no cover - NumPy is a project dependency
        pass
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _selection_key(value: Any) -> str:
    """Make labels countable while preserving distinguishable type/value pairs."""

    serializable = _serializable_selection(value)
    return f"{type(serializable).__name__}:{serializable!r}"


@dataclass(frozen=True)
class SelectionStabilityResult:
    """Agreement statistics for final model selections across repeated runs."""

    n_runs: int
    pairwise_agreement: float | None
    modal_selection: Any | None
    modal_frequency: float | None
    selection_counts: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_runs": self.n_runs,
            "pairwise_agreement": self.pairwise_agreement,
            "modal_selection": _serializable_selection(self.modal_selection),
            "modal_frequency": self.modal_frequency,
            "selection_counts": dict(self.selection_counts),
            "definition": (
                "fraction of unordered pairs of repeated runs that selected "
                "the same final model"
            ),
        }


@dataclass(frozen=True)
class SetSelectionStabilityResult:
    """Average pairwise Jaccard agreement for feature/model-set selections."""

    n_runs: int
    mean_pairwise_jaccard: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_runs": self.n_runs,
            "mean_pairwise_jaccard": self.mean_pairwise_jaccard,
            "definition": "mean Jaccard similarity across unordered selection-set pairs",
        }


def _extract_selection(record: Any, selection_key: str) -> Any:
    if isinstance(record, dict):
        if selection_key not in record:
            raise ValueError(f"Selection record is missing '{selection_key}'.")
        return record[selection_key]
    if hasattr(record, selection_key):
        return getattr(record, selection_key)
    return record


def selection_stability(
    selections: Sequence[Any],
    *,
    selection_key: str = "model",
) -> SelectionStabilityResult:
    """Calculate final-model selection agreement across repeated experiment runs."""

    resolved = [_extract_selection(record, selection_key) for record in selections]
    if not resolved:
        raise ValueError("selection_stability requires at least one selection.")

    labels_by_key: dict[str, Any] = {}
    keys: list[str] = []
    for selection in resolved:
        key = _selection_key(selection)
        labels_by_key.setdefault(key, _serializable_selection(selection))
        keys.append(key)
    counts = Counter(keys)
    modal_key, modal_count = max(counts.items(), key=lambda item: (item[1], item[0]))
    n_runs = len(keys)
    agreeing_pairs = sum(count * (count - 1) // 2 for count in counts.values())
    total_pairs = n_runs * (n_runs - 1) // 2

    # Render counts with user-readable model labels while retaining a stable
    # representation even when a caller supplied an unusual non-string label.
    rendered_counts = {
        str(labels_by_key[key]): count for key, count in sorted(counts.items())
    }
    return SelectionStabilityResult(
        n_runs=n_runs,
        pairwise_agreement=(agreeing_pairs / total_pairs if total_pairs else None),
        modal_selection=labels_by_key[modal_key],
        modal_frequency=modal_count / n_runs,
        selection_counts=rendered_counts,
    )


def set_selection_stability(selection_sets: Sequence[Iterable[Any]]) -> SetSelectionStabilityResult:
    """Calculate mean pairwise Jaccard agreement for repeated set selections."""

    sets = [set(selection) for selection in selection_sets]
    if not sets:
        raise ValueError("set_selection_stability requires at least one selection set.")
    if len(sets) < 2:
        return SetSelectionStabilityResult(n_runs=1, mean_pairwise_jaccard=None)

    similarities: list[float] = []
    for left, right in combinations(sets, 2):
        union = left | right
        # Two empty sets agree perfectly; this is a precise convention rather
        # than an invented measured value.
        similarities.append(1.0 if not union else len(left & right) / len(union))
    return SetSelectionStabilityResult(
        n_runs=len(sets),
        mean_pairwise_jaccard=sum(similarities) / len(similarities),
    )


calculate_selection_stability = selection_stability

