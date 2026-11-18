"""Constrained Pareto Model Selection and Transparent Energy/Carbon Accounting.

Implements the Review-3 / O4 requirements:
1. Multi-objective trade-off analysis between predictive quality and computational costs.
2. Pareto dominance computation and non-dominated frontier extraction.
3. Constraint enforcement (e.g. minimum ROC-AUC, maximum inference latency).
4. Full rejection auditing with auditable reasons for every candidate.
5. Transparent carbon and energy proxy modeling when direct hardware counters are unsupported.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any, Mapping, Optional, Sequence


@dataclass
class ModelCandidate:
    """Standardized representation of an evaluated candidate model."""

    candidate_id: str
    estimator_name: str
    hyperparameters: dict[str, Any]
    quality_scores: dict[str, float]
    cost_measurements: dict[str, float]
    energy_proxy_joules: Optional[float] = None
    carbon_proxy_grams: Optional[float] = None
    fidelity: Optional[dict[str, Any]] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "estimator_name": self.estimator_name,
            "hyperparameters": dict(self.hyperparameters),
            "quality_scores": dict(self.quality_scores),
            "cost_measurements": dict(self.cost_measurements),
            "energy_proxy_joules": self.energy_proxy_joules,
            "carbon_proxy_grams": self.carbon_proxy_grams,
            "fidelity": dict(self.fidelity) if self.fidelity else None,
        }


@dataclass
class ParetoSelectionResult:
    """Serializable record of Pareto model selection with full audit traceability."""

    selected_candidate: Optional[ModelCandidate]
    pareto_frontier: list[ModelCandidate]
    all_candidates: list[ModelCandidate]
    feasibility_audit: dict[str, dict[str, Any]]
    selection_strategy: str
    selection_rationale: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "selected_candidate": self.selected_candidate.to_dict() if self.selected_candidate else None,
            "pareto_frontier": [c.to_dict() for c in self.pareto_frontier],
            "all_candidates_count": len(self.all_candidates),
            "pareto_frontier_count": len(self.pareto_frontier),
            "feasibility_audit": self.feasibility_audit,
            "selection_strategy": self.selection_strategy,
            "selection_rationale": self.selection_rationale,
        }


def compute_energy_carbon_proxy(
    runtime_seconds: float,
    mean_cpu_percent: float,
    *,
    logical_cpu_count: Optional[int] = None,
    idle_power_watts: float = 15.0,
    max_tdp_watts: float = 65.0,
    grid_carbon_intensity_g_per_kwh: float | None = 475.0,
    carbon_intensity_source: str | None = None,
    carbon_intensity_region: str | None = None,
    carbon_intensity_timestamp: str | None = None,
) -> tuple[float, float | None, dict[str, Any]]:
    """Estimate proxy energy and carbon when hardware energy counters are unsupported.

    Notes on CPU utilization:
        psutil.Process.cpu_percent() measures cumulative CPU usage across all active
        threads, which can exceed 100.0% on multi-core systems (e.g. 400% on a 4+ core CPU).
        To prevent multi-threaded workloads from artificially saturating the TDP linear model
        at 100% power prematurely, utilization is normalized by the system's logical core count:
            cpu_fraction = mean_cpu_percent / (100.0 * logical_cpu_count)
        clamped to [0.0, 1.0].

    Returns:
        tuple: (estimated_joules, estimated_co2_grams, metadata_dict)
    """
    if logical_cpu_count is None or logical_cpu_count <= 0:
        import psutil
        logical_cpu_count = psutil.cpu_count(logical=True) or 1

    cpu_fraction = min(1.0, max(0.0, float(mean_cpu_percent) / (100.0 * float(logical_cpu_count))))
    estimated_power_watts = idle_power_watts + (max_tdp_watts - idle_power_watts) * cpu_fraction
    estimated_joules = max(0.0, estimated_power_watts * runtime_seconds)
    kwh = estimated_joules / (3600.0 * 1000.0)
    co2_grams = (
        max(0.0, kwh * float(grid_carbon_intensity_g_per_kwh))
        if grid_carbon_intensity_g_per_kwh is not None
        else None
    )

    metadata = {
        "is_measured": False,
        "status": "proxy_estimated",
        "method": "tdp_cpu_proxy_model",
        "assumptions": {
            "logical_cpu_count": logical_cpu_count,
            "idle_power_watts": idle_power_watts,
            "max_tdp_watts": max_tdp_watts,
            "grid_carbon_intensity_g_per_kwh": grid_carbon_intensity_g_per_kwh,
            "carbon_intensity_source": carbon_intensity_source,
            "carbon_intensity_region": carbon_intensity_region,
            "carbon_intensity_timestamp": carbon_intensity_timestamp,
        },
        "limitations": [
            "Hardware energy counters (RAPL/IPMI) were unsupported on the runtime platform.",
            "Values are modeled software proxy estimates derived from TDP and CPU utilization.",
            "Actual hardware energy consumption may differ based on DRAM, dynamic voltage/frequency scaling, and peripheral power.",
        ],
    }
    metadata["carbon_status"] = "proxy_estimated" if co2_grams is not None else "unavailable"
    return round(estimated_joules, 4), (round(co2_grams, 6) if co2_grams is not None else None), metadata


def check_candidate_constraints(
    candidate: ModelCandidate,
    constraints: Mapping[str, Any],
) -> tuple[bool, list[str]]:
    """Verify whether a candidate satisfies all defined operational constraints."""
    violations: list[str] = []

    # Quality constraints (must be >= threshold)
    if "min_roc_auc" in constraints:
        val = candidate.quality_scores.get("roc_auc")
        if val is None or val < constraints["min_roc_auc"]:
            violations.append(f"roc_auc ({val}) < min_roc_auc ({constraints['min_roc_auc']})")
    if "min_f1" in constraints:
        val = candidate.quality_scores.get("f1")
        if val is None or val < constraints["min_f1"]:
            violations.append(f"f1 ({val}) < min_f1 ({constraints['min_f1']})")
    if "min_pr_auc" in constraints:
        val = candidate.quality_scores.get("pr_auc")
        if val is None or val < constraints["min_pr_auc"]:
            violations.append(f"pr_auc ({val}) < min_pr_auc ({constraints['min_pr_auc']})")
    if "max_ece" in constraints:
        val = candidate.quality_scores.get("ece")
        if val is None or val > constraints["max_ece"]:
            violations.append(f"ece ({val}) > max_ece ({constraints['max_ece']})")

    # Resource constraints (must be <= threshold)
    if "max_runtime_seconds" in constraints:
        val = candidate.cost_measurements.get("wall_clock_seconds")
        if val is not None and val > constraints["max_runtime_seconds"]:
            violations.append(f"runtime ({val}s) > max_runtime ({constraints['max_runtime_seconds']}s)")
    if "max_memory_mb" in constraints:
        val = candidate.cost_measurements.get("peak_memory_mb")
        if val is not None and val > constraints["max_memory_mb"]:
            violations.append(f"memory ({val}MB) > max_memory ({constraints['max_memory_mb']}MB)")
    if "max_energy_proxy_joules" in constraints:
        val = candidate.energy_proxy_joules
        if val is None or val > constraints["max_energy_proxy_joules"]:
            violations.append(
                f"energy_proxy ({val}J) > max_energy_proxy_joules ({constraints['max_energy_proxy_joules']}J)"
            )
    if "max_carbon_proxy_grams" in constraints:
        val = candidate.carbon_proxy_grams
        if val is None or val > constraints["max_carbon_proxy_grams"]:
            violations.append(
                f"carbon_proxy ({val}g) > max_carbon_proxy_grams ({constraints['max_carbon_proxy_grams']}g)"
            )

    return len(violations) == 0, violations


def dominates(
    a: ModelCandidate,
    b: ModelCandidate,
    quality_metric: str = "roc_auc",
    cost_metric: str = "wall_clock_seconds",
) -> bool:
    """Return True if candidate 'a' Pareto-dominates candidate 'b' (higher quality, lower cost)."""
    q_a = a.quality_scores.get(quality_metric, -float("inf"))
    q_b = b.quality_scores.get(quality_metric, -float("inf"))
    c_a = a.cost_measurements.get(cost_metric, float("inf"))
    c_b = b.cost_measurements.get(cost_metric, float("inf"))

    # 'a' is at least as good in both, and strictly better in at least one
    no_worse = (q_a >= q_b) and (c_a <= c_b)
    strictly_better = (q_a > q_b) or (c_a < c_b)
    return no_worse and strictly_better


def extract_pareto_frontier(
    candidates: Sequence[ModelCandidate],
    quality_metric: str = "roc_auc",
    cost_metric: str = "wall_clock_seconds",
) -> list[ModelCandidate]:
    """Compute the non-dominated Pareto frontier from a set of candidates."""
    if not candidates:
        return []

    frontier: list[ModelCandidate] = []
    for cand_a in candidates:
        is_dominated = False
        for cand_b in candidates:
            if cand_a.candidate_id != cand_b.candidate_id and dominates(cand_b, cand_a, quality_metric, cost_metric):
                is_dominated = True
                break
        if not is_dominated:
            frontier.append(cand_a)

    # Sort frontier by quality descending
    frontier.sort(key=lambda c: (-c.quality_scores.get(quality_metric, 0.0), c.candidate_id))
    return frontier


def select_knee_point(
    frontier: Sequence[ModelCandidate],
    quality_metric: str = "roc_auc",
    cost_metric: str = "wall_clock_seconds",
) -> Optional[ModelCandidate]:
    """Select the balanced knee-point candidate on the Pareto frontier."""
    if not frontier:
        return None
    if len(frontier) == 1:
        return frontier[0]

    qualities = [c.quality_scores.get(quality_metric, 0.0) for c in frontier]
    costs = [c.cost_measurements.get(cost_metric, 0.0) for c in frontier]

    q_min, q_max = min(qualities), max(qualities)
    c_min, c_max = min(costs), max(costs)

    q_range = q_max - q_min if q_max > q_min else 1.0
    c_range = c_max - c_min if c_max > c_min else 1.0

    # Utopian point in normalized space: quality = 1.0 (max), cost = 0.0 (min)
    best_candidate = frontier[0]
    min_dist = float("inf")

    for cand, q, c in zip(frontier, qualities, costs):
        norm_q = (q - q_min) / q_range
        norm_c = (c - c_min) / c_range
        # Euclidean distance to utopian point (1.0, 0.0)
        dist = math.sqrt((1.0 - norm_q) ** 2 + norm_c ** 2)
        if dist < min_dist or (math.isclose(dist, min_dist) and cand.candidate_id < best_candidate.candidate_id):
            min_dist = dist
            best_candidate = cand

    return best_candidate


def constrained_pareto_selection(
    candidates: Sequence[ModelCandidate],
    constraints: Optional[Mapping[str, Any]] = None,
    strategy: str = "knee_point",
    quality_metric: str = "roc_auc",
    cost_metric: str = "wall_clock_seconds",
) -> ParetoSelectionResult:
    """Execute full constrained Pareto selection with rejection auditing."""
    constraints = constraints or {}
    feasibility_audit: dict[str, dict[str, Any]] = {}

    feasible_candidates: list[ModelCandidate] = []
    for cand in candidates:
        is_feasible, violations = check_candidate_constraints(cand, constraints)
        feasibility_audit[cand.candidate_id] = {
            "is_feasible": is_feasible,
            "violations": violations,
            "rejection_reason": "; ".join(violations) if not is_feasible else None,
        }
        if is_feasible:
            feasible_candidates.append(cand)

    if not feasible_candidates:
        return ParetoSelectionResult(
            selected_candidate=None,
            pareto_frontier=[],
            all_candidates=list(candidates),
            feasibility_audit=feasibility_audit,
            selection_strategy=strategy,
            selection_rationale="No candidate satisfied all defined operational constraints.",
        )

    pareto_frontier = extract_pareto_frontier(
        feasible_candidates,
        quality_metric=quality_metric,
        cost_metric=cost_metric,
    )

    # Mark non-Pareto candidates
    frontier_ids = {c.candidate_id for c in pareto_frontier}
    for cand in feasible_candidates:
        if cand.candidate_id not in frontier_ids:
            feasibility_audit[cand.candidate_id]["rejection_reason"] = "Pareto-dominated by another feasible candidate"

    selected: Optional[ModelCandidate] = None
    rationale = ""

    if strategy == "knee_point":
        selected = select_knee_point(pareto_frontier, quality_metric, cost_metric)
        rationale = (
            f"Selected knee-point on the feasible Pareto frontier balancing {quality_metric} "
            f"and {cost_metric}."
        )
    elif strategy == "best_quality":
        selected = max(pareto_frontier, key=lambda c: c.quality_scores.get(quality_metric, -float("inf")))
        rationale = f"Selected candidate with highest {quality_metric} on the feasible Pareto frontier."
    elif strategy == "lowest_cost":
        selected = min(pareto_frontier, key=lambda c: c.cost_measurements.get(cost_metric, float("inf")))
        rationale = f"Selected candidate with lowest {cost_metric} on the feasible Pareto frontier."
    else:
        raise ValueError(f"Unknown selection strategy: {strategy}")

    return ParetoSelectionResult(
        selected_candidate=selected,
        pareto_frontier=pareto_frontier,
        all_candidates=list(candidates),
        feasibility_audit=feasibility_audit,
        selection_strategy=strategy,
        selection_rationale=rationale,
    )
