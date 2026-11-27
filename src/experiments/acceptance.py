"""Evidence-gated acceptance harness for KLCAP-2026-00160.

The module deliberately separates *component verification* from *research
acceptance*. A deterministic unit check can pass while the corresponding
research claim remains ``INCONCLUSIVE`` or ``INVALID`` because the experiment
evidence is insufficient, reused, or incomparable. This prevents a green
test suite from being misrepresented as an accepted research result.

Historical artifacts in this repository pre-date the locked-partition
protocol. They may be inspected as exploratory evidence, but this harness
will never promote them to independent acceptance evidence.
"""

from __future__ import annotations

from datetime import UTC, datetime
import json
import logging
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

import numpy as np
import pandas as pd

from src.data.loader import load_dataset
from src.data.preprocessing import fit_transform_splits
from src.data.splitter import split_dataset
from src.data.validator import validate_bank_marketing_dataset
from src.db.database import init_db, record_acceptance_test
from src.experiments.config import collect_software_metadata
from src.metrics.slices import evaluate_condition_slices
from src.optimization.pareto import ModelCandidate, constrained_pareto_selection
from src.optimization.successive_halving import SuccessiveHalvingController

logger = logging.getLogger("experiments.acceptance")

VALID_STATUSES = {"PASS", "FAIL", "INCONCLUSIVE", "INVALID", "BLOCKED", "NOT IMPLEMENTED"}
KPI_IDS = (
    "KPI-1_Quality_Under_Budget",
    "KPI-2_Time_To_Target",
    "KPI-3_Search_Regret",
    "KPI-4_Calibration_Error",
    "KPI-5_Energy_Per_Candidate",
    "KPI-6_Selection_Stability",
)


def _utc_timestamp() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _read_json(path: Path) -> dict[str, Any]:
    """Return a JSON object or an empty mapping without treating a bad file as evidence."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return {}
    return value if isinstance(value, dict) else {}


def _load_summary_records(results_root: Path) -> list[dict[str, Any]]:
    """Load only well-formed aggregate records; do not mutate historical files."""
    path = results_root / "experiments_summary.json"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    if isinstance(value, dict):
        value = value.get("experiments", [])
    return [dict(row) for row in value if isinstance(row, Mapping)] if isinstance(value, list) else []


def _algorithm(record: Mapping[str, Any]) -> Optional[str]:
    experiment_id = str(record.get("experiment_id", "")).lower()
    task = str(record.get("task", record.get("algorithm", ""))).lower()
    if experiment_id.startswith("o2_") or "flaml" in experiment_id or task in {"binary_classification", "o2"}:
        return "O2"
    if experiment_id.startswith("o3_") or "multifidelity" in experiment_id or "multifidelity" in task:
        return "O3"
    return None


def _manifest_for(record: Mapping[str, Any], results_root: Path) -> dict[str, Any]:
    experiment_id = str(record.get("experiment_id", ""))
    return _read_json(results_root / "metrics" / f"{experiment_id}_manifest.json") if experiment_id else {}


def _metric_for(record: Mapping[str, Any], results_root: Path) -> dict[str, Any]:
    experiment_id = str(record.get("experiment_id", ""))
    return _read_json(results_root / "metrics" / f"{experiment_id}.json") if experiment_id else {}


def _normalise_ratio(value: Any) -> tuple[float, ...] | None:
    if isinstance(value, Mapping):
        try:
            return tuple(float(value[key]) for key in ("train_size", "validation_size", "test_size"))
        except (KeyError, TypeError, ValueError):
            return None
    if isinstance(value, (list, tuple)) and len(value) == 3:
        try:
            return tuple(float(item) for item in value)
        except (TypeError, ValueError):
            return None
    return None


def _experiment_envelope(record: Mapping[str, Any], manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Extract the fields that must agree before comparing O2 with O3."""
    configuration = manifest.get("configuration", {}) if isinstance(manifest.get("configuration"), Mapping) else {}
    dataset = manifest.get("dataset", {}) if isinstance(manifest.get("dataset"), Mapping) else {}
    baseline_cfg = configuration.get("baseline", {}) if isinstance(configuration.get("baseline"), Mapping) else {}
    mf_cfg = configuration.get("multifidelity", {}) if isinstance(configuration.get("multifidelity"), Mapping) else {}
    split_cfg = configuration.get("split", {}) if isinstance(configuration.get("split"), Mapping) else {}
    evidence = manifest.get("evidence", {}) if isinstance(manifest.get("evidence"), Mapping) else {}
    resource = manifest.get("resource_boundary", {}) if isinstance(manifest.get("resource_boundary"), Mapping) else {}
    estimator_list = mf_cfg.get("estimator_list") or baseline_cfg.get("estimator_list") or configuration.get("estimator_list")
    n_jobs = mf_cfg.get("n_jobs", baseline_cfg.get("n_jobs", configuration.get("n_jobs")))
    budget = configuration.get("budget_seconds") or mf_cfg.get("time_budget_seconds") or baseline_cfg.get("time_budget_seconds") or record.get("budget")
    seed = configuration.get("random_seed") or split_cfg.get("seed") or record.get("seed")
    return {
        "dataset": dataset.get("name") or record.get("dataset"),
        "dataset_version": dataset.get("sha256"),
        "split_manifest_sha256": evidence.get("split_manifest_sha256"),
        "split_ratios": _normalise_ratio(split_cfg) or _normalise_ratio(dataset.get("split_ratios")),
        "seed": seed,
        "budget_seconds": budget,
        "n_jobs": n_jobs,
        "estimator_list": estimator_list,
        "resource_boundary": resource.get("name"),
        "evaluation_mode": evidence.get("evaluation_mode"),
        "evidence_classification": evidence.get("classification"),
        "hardware_fingerprint": resource.get("hardware_fingerprint"),
    }


def validate_comparison_fairness(
    baseline_env: Mapping[str, Any], candidate_env: Mapping[str, Any]
) -> dict[str, Any]:
    """Reject comparisons whose declared data or resource envelopes differ."""
    mismatches: list[str] = []
    fields = (
        "dataset", "dataset_version", "split_manifest_sha256", "split_ratios", "seed",
        "budget_seconds", "n_jobs", "estimator_list", "resource_boundary",
    )
    for field in fields:
        baseline_value = baseline_env.get(field)
        candidate_value = candidate_env.get(field)
        # Lightweight callers may not have manifests. Completeness is enforced
        # separately before any KPI can become PASS.
        if baseline_value is None and candidate_value is None:
            continue
        if baseline_value != candidate_value:
            mismatches.append(f"{field} mismatch: baseline={baseline_value!r} vs candidate={candidate_value!r}")
    return {
        "is_fair": not mismatches,
        "mismatches": mismatches,
        "status": "FAIR_COMPARISON" if not mismatches else "REJECTED_UNEQUAL_CONDITIONS",
    }


def _complete_envelope(envelope: Mapping[str, Any]) -> list[str]:
    required = (
        "dataset_version", "split_manifest_sha256", "split_ratios", "seed", "budget_seconds",
        "n_jobs", "estimator_list", "resource_boundary", "evaluation_mode", "evidence_classification",
    )
    return [field for field in required if envelope.get(field) in (None, "", [])]


def _is_independent_acceptance(envelope: Mapping[str, Any]) -> bool:
    return (
        envelope.get("evaluation_mode") == "acceptance"
        and envelope.get("evidence_classification") == "independent_acceptance"
        and bool(envelope.get("split_manifest_sha256"))
    )


def _numeric(record: Mapping[str, Any], field: str) -> float | None:
    try:
        value = float(record.get(field))
    except (TypeError, ValueError):
        return None
    return value if np.isfinite(value) else None


def _percentile(values: Iterable[float], percentile: float) -> float | None:
    array = np.asarray(list(values), dtype=float)
    return float(np.percentile(array, percentile)) if len(array) else None


def _mean_ci(values: Iterable[float], *, seed: int = 42) -> dict[str, float] | None:
    """Return a deterministic bootstrap interval for a diagnostic mean."""
    array = np.asarray(list(values), dtype=float)
    if len(array) < 2:
        return None
    samples = np.random.default_rng(seed).choice(array, size=(2000, len(array)), replace=True).mean(axis=1)
    return {
        "mean": round(float(array.mean()), 6),
        "lower_95": round(float(np.percentile(samples, 2.5)), 6),
        "upper_95": round(float(np.percentile(samples, 97.5)), 6),
        "n": int(len(array)),
    }


def _pair_records(records: list[dict[str, Any]], results_root: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Pair O2/O3 records only where their declared envelopes match."""
    enriched: list[dict[str, Any]] = []
    for record in records:
        algorithm = _algorithm(record)
        if algorithm is None:
            continue
        manifest = _manifest_for(record, results_root)
        enriched.append({
            "record": record,
            "algorithm": algorithm,
            "manifest": manifest,
            "metrics": _metric_for(record, results_root),
            "envelope": _experiment_envelope(record, manifest),
        })
    baseline = [item for item in enriched if item["algorithm"] == "O2"]
    candidate = [item for item in enriched if item["algorithm"] == "O3"]
    pairs: list[dict[str, Any]] = []
    used_candidate_ids: set[str] = set()
    for o2 in baseline:
        matching = [
            o3 for o3 in candidate
            if str(o3["record"].get("experiment_id", "")) not in used_candidate_ids
            and validate_comparison_fairness(o2["envelope"], o3["envelope"])["is_fair"]
        ]
        if matching:
            o3 = matching[-1]
            used_candidate_ids.add(str(o3["record"].get("experiment_id", "")))
            pairs.append({"o2": o2, "o3": o3})
    warnings: list[str] = []
    if not pairs:
        warnings.append("No O2/O3 pair has a complete, matching frozen comparison envelope.")
    for item in enriched:
        missing = _complete_envelope(item["envelope"])
        if missing:
            warnings.append(f"{item['record'].get('experiment_id', 'unknown')}: missing envelope fields {', '.join(missing)}.")
    return pairs, sorted(set(warnings))


def _kpi_result(
    *, kpi_id: str, title: str, target: str, status: str, baseline: Any = None,
    achieved: Any = None, evidence: Optional[Mapping[str, Any]] = None, notes: str,
) -> dict[str, Any]:
    if status not in VALID_STATUSES:
        raise ValueError(f"Unsupported acceptance status {status!r}")
    return {
        "kpi_id": kpi_id, "title": title, "target": target, "status": status,
        "baseline": baseline, "achieved": achieved, "evidence": dict(evidence or {}), "notes": notes,
    }


def _status_from_evidence(
    pairs: list[dict[str, Any]], warnings: list[str], *, required_pairs: int = 1
) -> tuple[str, str]:
    if not pairs:
        if any("missing envelope fields" in warning for warning in warnings):
            return "INVALID", (
                "Historical comparison artifacts lack the frozen envelope metadata required to establish "
                "a valid equal-budget comparison."
            )
        return "INCONCLUSIVE", "No complete matched O2/O3 evidence pair is available."
    independent = all(
        _is_independent_acceptance(pair["o2"]["envelope"])
        and _is_independent_acceptance(pair["o3"]["envelope"])
        for pair in pairs
    )
    if not independent:
        return "INVALID", (
            "The available comparison is historical/exploratory or lacks a locked independent acceptance partition; "
            "it cannot support an acceptance claim."
        )
    if len(pairs) < required_pairs:
        return "INCONCLUSIVE", f"Only {len(pairs)} matched independent pair(s) are available; {required_pairs} are required."
    if warnings:
        return "INVALID", "Comparison envelope metadata is incomplete."
    return "PASS", "Evidence prerequisites satisfied."


def _all_mandatory_pass(statuses: Iterable[str]) -> bool:
    """Central acceptance gate: any non-PASS mandatory item blocks acceptance."""
    return all(status == "PASS" for status in statuses)


def _comparable_energy_accounting(
    baseline: Any, candidate: Any
) -> tuple[bool, str]:
    """Validate that two energy values use the same declared measurement basis."""
    if not isinstance(baseline, Mapping) or not isinstance(candidate, Mapping):
        return False, "Missing structured energy accounting in one or both experiment metrics."
    if baseline.get("method") != candidate.get("method"):
        return False, "O2 and O3 use different energy measurement methods."
    if baseline.get("resource_boundary") and candidate.get("resource_boundary") and baseline.get("resource_boundary") != candidate.get("resource_boundary"):
        return False, "O2 and O3 use different energy resource boundaries."
    baseline_value = _numeric(baseline, "per_candidate_joules")
    candidate_value = _numeric(candidate, "per_candidate_joules")
    if baseline_value is None or candidate_value is None or baseline_value <= 0:
        return False, "Energy per candidate is missing or non-positive."
    return True, "Comparable energy accounting is available."


def calculate_kpis(results_root: str | Path = "results") -> dict[str, dict[str, Any]]:
    """Calculate all KPI statuses from persisted experiment evidence only."""
    root = Path(results_root)
    pairs, warnings = _pair_records(_load_summary_records(root), root)
    pair_ids = [{
        "o2_experiment_id": pair["o2"]["record"].get("experiment_id"),
        "o3_experiment_id": pair["o3"]["record"].get("experiment_id"),
    } for pair in pairs]
    evidence = {"matched_pairs": pair_ids, "pair_count": len(pairs), "warnings": warnings}

    # KPI-1: quality under equal budget.
    prerequisite, reason = _status_from_evidence(pairs, warnings)
    quality = []
    for pair in pairs:
        o2_value = _numeric(pair["o2"]["record"], "test_roc_auc")
        o3_value = _numeric(pair["o3"]["record"], "test_roc_auc")
        if o2_value is not None and o3_value is not None and o2_value > 0:
            quality.append({"o2": o2_value, "o3": o3_value, "relative_improvement": (o3_value - o2_value) / o2_value})
    if prerequisite == "PASS" and not quality:
        kpi1_status, kpi1_notes = "INCONCLUSIVE", "Matched experiments lack ROC-AUC values."
    elif prerequisite == "PASS":
        kpi1_status = "PASS" if min(row["relative_improvement"] for row in quality) >= 0.05 else "FAIL"
        kpi1_notes = "All independent conditions meet the 5% relative ROC-AUC target." if kpi1_status == "PASS" else "At least one independent condition misses the 5% relative ROC-AUC target."
    else:
        kpi1_status, kpi1_notes = prerequisite, reason
    kpi1 = _kpi_result(
        kpi_id="KPI-1_Quality_Under_Budget", title="Quality under equal budget",
        target="O3 ROC-AUC >= 1.05 × O2 ROC-AUC, or approved domain threshold", status=kpi1_status,
        baseline=[row["o2"] for row in quality], achieved=[row["o3"] for row in quality],
        evidence={**evidence, "condition_values": quality, "relative_improvement_ci": _mean_ci(row["relative_improvement"] for row in quality)}, notes=kpi1_notes,
    )

    # KPI-2: only 30+ valid matched trials can produce p95/p99 conclusions.
    prerequisite, reason = _status_from_evidence(pairs, warnings, required_pairs=30)
    timing = []
    for pair in pairs:
        o2_value = _numeric(pair["o2"]["record"], "runtime")
        o3_value = _numeric(pair["o3"]["record"], "runtime")
        if o2_value is not None and o3_value is not None and o2_value > 0:
            timing.append({"o2_seconds": o2_value, "o3_seconds": o3_value, "ratio": o3_value / o2_value})
    o2_times, o3_times, ratios = ([row[key] for row in timing] for key in ("o2_seconds", "o3_seconds", "ratio"))
    if prerequisite == "PASS" and len(timing) < 30:
        kpi2_status, kpi2_notes = "INCONCLUSIVE", "At least 30 valid matched timing trials per condition are required for p95."
    elif prerequisite == "PASS":
        kpi2_status = "PASS" if (_percentile(ratios, 95) or float("inf")) <= 0.80 else "FAIL"
        kpi2_notes = "Measured p95 O3/O2 runtime ratio satisfies the <=0.80 target." if kpi2_status == "PASS" else "Measured p95 O3/O2 runtime ratio exceeds 0.80."
    else:
        kpi2_status, kpi2_notes = prerequisite, reason
    kpi2 = _kpi_result(
        kpi_id="KPI-2_Time_To_Target", title="Time to target",
        target="p95(O3 runtime / O2 runtime) <= 0.80 at equal or better functional quality; >=30 trials/condition", status=kpi2_status,
        baseline={"p50": _percentile(o2_times, 50), "p95": _percentile(o2_times, 95), "p99": _percentile(o2_times, 99)},
        achieved={"p50": _percentile(o3_times, 50), "p95": _percentile(o3_times, 95), "p99": _percentile(o3_times, 99), "p95_ratio": _percentile(ratios, 95)},
        evidence={**evidence, "timing_trials": timing, "required_trials_per_condition": 30}, notes=kpi2_notes,
    )

    # KPI-3: within-search hindsight regret is not the requested cross-method oracle.
    prerequisite, reason = _status_from_evidence(pairs, warnings)
    oracle_rows = []
    for pair in pairs:
        o2_regret = pair["o2"]["metrics"].get("cross_method_regret")
        o3_regret = pair["o3"]["metrics"].get("cross_method_regret")
        if isinstance(o2_regret, Mapping) and isinstance(o3_regret, Mapping):
            oracle_rows.append({"o2": o2_regret, "o3": o3_regret})
    if prerequisite != "PASS":
        kpi3_status, kpi3_notes = prerequisite, reason
    elif not oracle_rows:
        kpi3_status, kpi3_notes = "INVALID", "No pre-declared cross-method regret oracle is persisted; within-search hindsight regret is not a substitute."
    else:
        regret_ratios, critical_worse = [], False
        for row in oracle_rows:
            o2_value, o3_value = _numeric(row["o2"], "value"), _numeric(row["o3"], "value")
            if o2_value is not None and o3_value is not None and o2_value > 0:
                regret_ratios.append(o3_value / o2_value)
                critical_worse = critical_worse or bool(row["o3"].get("critical_condition_worse", False))
        if not regret_ratios:
            kpi3_status, kpi3_notes = "INCONCLUSIVE", "Persisted oracle records lack numeric regret values."
        else:
            kpi3_status = "PASS" if max(regret_ratios) <= 0.80 and not critical_worse else "FAIL"
            kpi3_notes = "Cross-method oracle evidence meets the regret target." if kpi3_status == "PASS" else "Cross-method regret exceeds the target or a critical condition is worse."
    kpi3 = _kpi_result(
        kpi_id="KPI-3_Search_Regret", title="Search regret", target="O3 regret <= 0.80 × O2; no critical condition worse", status=kpi3_status,
        evidence={**evidence, "oracle_records": oracle_rows}, notes=kpi3_notes,
    )

    # KPI-4: calibration.
    prerequisite, reason = _status_from_evidence(pairs, warnings)
    calibration = []
    for pair in pairs:
        o2_value = _numeric(pair["o2"]["record"], "calibration_error")
        o3_value = _numeric(pair["o3"]["record"], "calibration_error")
        if o2_value is not None and o3_value is not None:
            calibration.append({"o2_ece": o2_value, "o3_ece": o3_value, "delta": o3_value - o2_value})
    if prerequisite == "PASS" and not calibration:
        kpi4_status, kpi4_notes = "INCONCLUSIVE", "Matched experiments lack calibration error values."
    elif prerequisite == "PASS":
        kpi4_status = "PASS" if all(row["o3_ece"] <= 0.05 and row["o3_ece"] <= row["o2_ece"] for row in calibration) else "FAIL"
        kpi4_notes = "O3 meets ECE <= 0.05 and is not worse than O2 in every matched condition." if kpi4_status == "PASS" else "O3 exceeds 0.05 ECE or is worse than O2 in at least one condition."
    else:
        kpi4_status, kpi4_notes = prerequisite, reason
    kpi4 = _kpi_result(
        kpi_id="KPI-4_Calibration_Error", title="Calibration error", target="O3 ECE <= 0.05 and no worse than O2", status=kpi4_status,
        baseline=[row["o2_ece"] for row in calibration], achieved=[row["o3_ece"] for row in calibration],
        evidence={**evidence, "condition_values": calibration, "delta_ci": _mean_ci(row["delta"] for row in calibration)}, notes=kpi4_notes,
    )

    # KPI-5: same method, same boundary, explicit totals and candidate counts.
    prerequisite, reason = _status_from_evidence(pairs, warnings)
    energy, energy_errors = [], []
    for pair in pairs:
        o2_energy = pair["o2"]["metrics"].get("energy_accounting", {})
        o3_energy = pair["o3"]["metrics"].get("energy_accounting", {})
        comparable, error = _comparable_energy_accounting(o2_energy, o3_energy)
        if not comparable:
            energy_errors.append(error)
            continue
        o2_value, o3_value = _numeric(o2_energy, "per_candidate_joules"), _numeric(o3_energy, "per_candidate_joules")
        assert o2_value is not None and o3_value is not None
        energy.append({"o2_joules": o2_value, "o3_joules": o3_value, "ratio": o3_value / o2_value, "method": o2_energy.get("method")})
    if prerequisite != "PASS":
        kpi5_status, kpi5_notes = prerequisite, reason
    elif energy_errors:
        kpi5_status, kpi5_notes = "INVALID", "; ".join(sorted(set(energy_errors)))
    elif not energy:
        kpi5_status, kpi5_notes = "INCONCLUSIVE", "No comparable per-candidate energy records are available."
    else:
        kpi5_status = "PASS" if max(row["ratio"] for row in energy) <= 0.80 else "FAIL"
        kpi5_notes = "Comparable energy accounting meets the <=0.80 target." if kpi5_status == "PASS" else "Comparable energy accounting exceeds the <=0.80 target."
    kpi5 = _kpi_result(
        kpi_id="KPI-5_Energy_Per_Candidate", title="Energy per candidate", target="O3 energy/candidate <= 0.80 × O2 without critical quality regression", status=kpi5_status,
        baseline=[row["o2_joules"] for row in energy], achieved=[row["o3_joules"] for row in energy],
        evidence={**evidence, "condition_values": energy, "measurement_errors": sorted(set(energy_errors))}, notes=kpi5_notes,
    )

    # KPI-6: repeated selections, not a single fixed-seed observation.
    prerequisite, reason = _status_from_evidence(pairs, warnings, required_pairs=5)
    selections = [{"o2_selection": str(pair["o2"]["record"].get("model")), "o3_selection": str(pair["o3"]["record"].get("model"))}
                  for pair in pairs if pair["o2"]["record"].get("model") and pair["o3"]["record"].get("model")]
    if prerequisite != "PASS":
        kpi6_status, kpi6_notes = prerequisite, reason
    elif len(selections) < 5:
        kpi6_status, kpi6_notes = "INCONCLUSIVE", "At least five independent repeated pairs are required to report a stability rate."
    else:
        o2_mode = max(set(row["o2_selection"] for row in selections), key=lambda value: sum(row["o2_selection"] == value for row in selections))
        o3_mode = max(set(row["o3_selection"] for row in selections), key=lambda value: sum(row["o3_selection"] == value for row in selections))
        o2_rate = sum(row["o2_selection"] == o2_mode for row in selections) / len(selections)
        o3_rate = sum(row["o3_selection"] == o3_mode for row in selections) / len(selections)
        resource_improved = bool(energy) and max(row["ratio"] for row in energy) <= 0.80
        kpi6_status = "PASS" if o3_rate >= o2_rate + 0.03 or (o3_rate >= o2_rate - 0.01 and resource_improved) else "FAIL"
        kpi6_notes = "Selection stability meets the specified improvement/trade-off rule." if kpi6_status == "PASS" else "Selection stability does not meet the specified improvement/trade-off rule."
    kpi6 = _kpi_result(
        kpi_id="KPI-6_Selection_Stability", title="Selection stability", target="O3 >= O2 + 3pp, or within 1pp while a primary resource KPI improves >=20%", status=kpi6_status,
        evidence={**evidence, "selection_trials": selections, "minimum_repeated_pairs": 5}, notes=kpi6_notes,
    )
    return {result["kpi_id"]: result for result in (kpi1, kpi2, kpi3, kpi4, kpi5, kpi6)}


def verify_ac1_representative_operation() -> dict[str, Any]:
    """Verify component-level split and slice preconditions for AC-1."""
    dataset = load_dataset("bank/bank-full.csv", target_column="y")
    split = split_dataset(dataset, target_column="y", random_state=42)
    split.assert_no_overlap()
    prepared = fit_transform_splits(split)
    slices = evaluate_condition_slices(pd.concat([split.X_test, split.y_test], axis=1), split.y_test, np.full(len(split.y_test), 0.117), threshold=0.5)
    return {
        "criterion": "AC-1", "title": "Representative operation preconditions", "status": "PASS",
        "scope": "component verification only; research performance requires KPI evidence",
        "train_size": len(split.X_train), "validation_size": len(split.X_validation), "test_size": len(split.X_test),
        "zero_overlap": True, "duration_excluded": "duration" not in prepared.input_features, "slices_evaluated": sorted(slices),
        "details": "Disjoint deterministic partitions, training-only preprocessing, and condition slice machinery were verified.",
    }


def verify_ac2_boundary_and_failure_operation() -> dict[str, Any]:
    """Verify safe abstention when no candidate meets a hard constraint."""
    candidates = [
        ModelCandidate("c1", "rf", {}, {"roc_auc": 0.70}, {"wall_clock_seconds": 5.0}),
        ModelCandidate("c2", "lrl2", {}, {"roc_auc": 0.65}, {"wall_clock_seconds": 1.0}),
    ]
    result = constrained_pareto_selection(candidates, constraints={"min_roc_auc": 0.85}, strategy="knee_point")
    passed = result.selected_candidate is None and "no candidate satisfied" in result.selection_rationale.lower()
    return {
        "criterion": "AC-2", "title": "Boundary and degraded abstention", "status": "PASS" if passed else "FAIL",
        "abstention_verified": passed, "selection_rationale": result.selection_rationale,
        "details": "The selection layer abstains rather than emitting an infeasible model.",
    }


def verify_ac3_independent_acceptance_evidence(results_root: str | Path = "results") -> dict[str, Any]:
    """Check whether stored evidence is labelled as locked independent acceptance evidence."""
    root = Path(results_root)
    independent_ids = []
    for record in _load_summary_records(root):
        if _is_independent_acceptance(_experiment_envelope(record, _manifest_for(record, root))):
            independent_ids.append(str(record.get("experiment_id")))
    return {
        "criterion": "AC-3", "title": "Independent acceptance evidence",
        "status": "PASS" if independent_ids else "INVALID", "independent_experiment_ids": independent_ids,
        "details": "Locked independent acceptance evidence is present; pairing still determines individual KPI validity." if independent_ids else "No stored experiment has a locked independent acceptance partition. Historical test predictions are exploratory only.",
    }


def verify_ac4_frozen_resource_envelope(results_root: str | Path = "results") -> dict[str, Any]:
    """Verify persisted envelopes instead of inferring equality from installed packages."""
    root = Path(results_root)
    pairs, warnings = _pair_records(_load_summary_records(root), root)
    status = "INCONCLUSIVE" if not pairs else ("INVALID" if warnings else "PASS")
    details = "No complete matched O2/O3 envelopes are persisted." if not pairs else ("At least one envelope is incomplete; see evidence warnings." if warnings else "Every paired experiment declares matching frozen data and resource envelope fields.")
    return {
        "criterion": "AC-4", "title": "Frozen resource envelope", "status": status,
        "pair_count": len(pairs), "warnings": warnings, "software_metadata": collect_software_metadata(), "details": details,
    }


def verify_nt1_research_contribution(results_root: str | Path = "results") -> dict[str, Any]:
    """Inject an unsupported claim and verify that the overall gate blocks it."""
    kpi1 = calculate_kpis(results_root)["KPI-1_Quality_Under_Budget"]
    injected_statuses = ["PASS", "FAIL", "PASS"]
    detected = not _all_mandatory_pass(injected_statuses)
    return {
        "test_id": "NT-1", "title": "Unsupported O3 contribution claim is blocked", "status": "PASS" if detected else "FAIL",
        "trigger": "Injected FAIL quality-under-budget result in an otherwise passing acceptance set.",
        "detection_result": {"injected_statuses": injected_statuses, "current_kpi_1_status": kpi1["status"]},
        "safe_response": "Acceptance remains non-PASS when the O3 contribution is not proven.",
        "recovery_procedure": "Run a pre-registered locked-partition O2/O3 comparison under the frozen envelope.",
        "details": "The guard prevents a newer algorithm from being accepted merely because it is implemented.",
    }


def verify_nt2_interface_state_recovery() -> dict[str, Any]:
    """Exercise schema validation as an injected invalid-input recovery path."""
    report = validate_bank_marketing_dataset(pd.DataFrame({"age": [25], "job": ["admin."], "y": ["not-a-target"]}))
    detected = bool(report.errors)
    return {
        "test_id": "NT-2", "title": "Invalid input is detected before execution", "status": "PASS" if detected else "FAIL",
        "trigger": "Malformed dataset row with incomplete schema and invalid target.", "detection_result": {"error_count": len(report.errors)},
        "safe_response": "Validation rejects the input before a search begins; no result is accepted.",
        "recovery_procedure": "Correct schema/domain errors and revalidate the dataset.",
        "details": "This is a component recovery check; HTTP/database fault injection is covered by integration tests.",
    }


def verify_nt3_overclaiming_generalization(results_root: str | Path = "results") -> dict[str, Any]:
    """Inject historical evidence and verify it cannot be labelled independent."""
    ac3 = verify_ac3_independent_acceptance_evidence(results_root)
    injected_envelope = {
        "evaluation_mode": "exploratory",
        "evidence_classification": "historical_exploratory",
        "split_manifest_sha256": "fixture",
    }
    detected = not _is_independent_acceptance(injected_envelope)
    return {
        "test_id": "NT-3", "title": "Unsupported generalisation is labelled", "status": "PASS" if detected else "FAIL",
        "trigger": "Inject historical Bank Marketing evidence as independent/generalised proof.", "detection_result": {"current_ac_3": ac3["status"], "injected_is_independent": _is_independent_acceptance(injected_envelope)},
        "safe_response": "Report labels results exploratory and withholds acceptance/generalisation claims.",
        "recovery_procedure": "Acquire a pre-registered separate acceptance dataset or assessor-controlled partition.", "details": ac3["details"],
    }


def verify_nt4_library_independence() -> dict[str, Any]:
    """Confirm the promotion controller is project code, not a FLAML wrapper."""
    own_module = SuccessiveHalvingController.__module__ == "src.optimization.successive_halving"
    has_run = callable(getattr(SuccessiveHalvingController, "run", None))
    return {
        "test_id": "NT-4", "title": "Research contribution is independently implemented", "status": "PASS" if own_module and has_run else "FAIL",
        "trigger": "Inspect whether O3 delegates to O2 AutoML rather than executing promotion logic.",
        "detection_result": {"controller_module": SuccessiveHalvingController.__module__, "has_run": has_run},
        "safe_response": "The report identifies O3 as a custom Successive Halving/Pareto layer.",
        "recovery_procedure": "Restore a separately testable promotion/pruning implementation if this check fails.",
        "details": "Module ownership does not prove performance; KPI evidence remains mandatory.",
    }


def verify_nt5_unequal_comparison_detection() -> dict[str, Any]:
    """Verify a mismatched envelope is rejected rather than averaged together."""
    base = {
        "dataset": "bank/bank-full.csv", "dataset_version": "sha256:fixture", "split_manifest_sha256": "fixture-split",
        "split_ratios": (0.64, 0.16, 0.20), "seed": 42, "budget_seconds": 120.0, "n_jobs": 1,
        "estimator_list": ["rf", "lrl2"], "resource_boundary": "search_only_v1",
    }
    rejection = validate_comparison_fairness(base, {**base, "budget_seconds": 300.0, "n_jobs": 2})
    detected = not rejection["is_fair"] and len(rejection["mismatches"]) == 2
    return {
        "test_id": "NT-5", "title": "Unequal comparison envelope is rejected", "status": "PASS" if detected else "FAIL",
        "trigger": "Budget and parallelism differ between O2 and O3.", "detection_result": rejection,
        "safe_response": "Comparison is rejected and cannot contribute to any KPI.",
        "recovery_procedure": "Re-run both methods under one versioned frozen envelope.",
        "details": "The guard checks data identity, split, seed, budget, parallelism, estimator space, and boundary.",
    }


def verify_nt6_uncertainty_and_operational_cost(results_root: str | Path = "results") -> dict[str, Any]:
    """Inject incompatible direct/proxy telemetry and verify it is rejected."""
    kpi5 = calculate_kpis(results_root)["KPI-5_Energy_Per_Candidate"]
    comparable, reason = _comparable_energy_accounting(
        {"method": "direct_meter", "per_candidate_joules": 10.0},
        {"method": "tdp_cpu_proxy_model", "per_candidate_joules": 7.0},
    )
    detected = not comparable
    return {
        "test_id": "NT-6", "title": "Incomplete energy/uncertainty evidence is not accepted", "status": "PASS" if detected else "FAIL",
        "trigger": "Injected incompatible direct-meter and TDP-proxy energy accounting.", "detection_result": {"kpi_5_status": kpi5["status"], "injected_reason": reason},
        "safe_response": "KPI-5 remains non-PASS and output retains proxy/measurement limitations.",
        "recovery_procedure": "Use the same declared energy method, boundary, and repeated controlled trials for both methods.",
        "details": "Runtime, energy method, failures, and uncertainty must be persisted before resource claims are accepted.",
    }


def _criterion_from_components(
    component: Mapping[str, Any], *, required_kpis: Iterable[Mapping[str, Any]] = ()
) -> dict[str, Any]:
    """Downgrade a passing component check when its mandatory acceptance evidence is non-PASS."""
    result = dict(component)
    statuses = [str(kpi.get("status", "INVALID")) for kpi in required_kpis]
    if result.get("status") == "PASS" and statuses and any(status != "PASS" for status in statuses):
        result["status"] = "INCONCLUSIVE" if any(status == "INCONCLUSIVE" for status in statuses) else "INVALID"
        result["details"] = "Component checks passed, but mandatory KPI evidence is not fully PASS."
    return result


def run_full_acceptance_suite(
    output_path: str | Path = "results/acceptance/acceptance_report_current.json",
    db_path: str | Path = "results/experiments.db", *, results_root: str | Path = "results", persist: bool = False,
) -> dict[str, Any]:
    """Generate a non-destructive, machine-readable acceptance decision.

    Persisting rows to the historical SQLite database is opt-in. The default
    never overwrites the legacy acceptance report.
    """
    root, output = Path(results_root), Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    kpis = calculate_kpis(root)
    ac = {
        "AC-1": _criterion_from_components(verify_ac1_representative_operation(), required_kpis=kpis.values()),
        "AC-2": _criterion_from_components(verify_ac2_boundary_and_failure_operation(), required_kpis=(kpis["KPI-1_Quality_Under_Budget"],)),
        "AC-3": verify_ac3_independent_acceptance_evidence(root),
        "AC-4": verify_ac4_frozen_resource_envelope(root),
    }
    nts = {
        "NT-1": verify_nt1_research_contribution(root), "NT-2": verify_nt2_interface_state_recovery(),
        "NT-3": verify_nt3_overclaiming_generalization(root), "NT-4": verify_nt4_library_independence(),
        "NT-5": verify_nt5_unequal_comparison_detection(), "NT-6": verify_nt6_uncertainty_and_operational_cost(root),
    }
    statuses = [item["status"] for item in kpis.values()] + [item["status"] for item in ac.values()] + [item["status"] for item in nts.values()]
    all_passed = _all_mandatory_pass(statuses)
    report = {
        "schema_version": "2.0", "project": "KLCAP-2026-00160",
        "title": "Budget-Aware AutoML Orchestrator with Multi-Fidelity Search and Carbon-Normalised Model Selection",
        "generated_at": _utc_timestamp(),
        "evidence_policy": {"historical_results": "exploratory_only", "independent_acceptance_required": True, "legacy_report_preserved": "results/acceptance/acceptance_report.json"},
        "acceptance_criteria": ac, "negative_tests": nts, "kpi_summary": kpis,
        "overall_status": "PASS" if all_passed else "NON_PASS", "all_passed": all_passed,
        "decision_rationale": "All mandatory criteria, negative tests, and KPIs are PASS." if all_passed else "Overall acceptance is non-PASS because at least one mandatory KPI, acceptance criterion, or negative test is not PASS.",
    }
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if persist:
        init_db(db_path)
        for test_id, result in ac.items():
            record_acceptance_test(test_id, "AC", result["status"], details=str(result.get("details", "")), db_path=db_path)
        for test_id, result in nts.items():
            record_acceptance_test(test_id, "NT", result["status"], details=str(result.get("details", "")), db_path=db_path)
        for test_id, result in kpis.items():
            record_acceptance_test(test_id, "KPI", result["status"], details=str(result.get("notes", "")), db_path=db_path)
    return report
