"""Compact, reproducible acceptance campaign for the Bank Marketing study."""

from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, stdev
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier

from src.data.preprocessing import fit_transform_splits
from src.data.registry import load_and_validate_registered_dataset
from src.data.splitter import split_dataset
from src.experiments.artifacts import write_json
from src.experiments.baseline import run_baseline_experiment
from src.experiments.config import load_config, resolve_repo_path
from src.experiments.multifidelity_experiment import run_multifidelity_experiment
from src.metrics.classification import evaluate_classification
from src.metrics.regret import calculate_search_regret
from src.metrics.stability import selection_stability


class AcceptanceComparisonError(ValueError):
    """Raised when two runs cannot be treated as a controlled comparison."""


def _summary_stats(values: Iterable[float]) -> dict[str, Any]:
    data = [float(value) for value in values]
    if not data:
        return {"n": 0, "mean": None, "std": None, "ci95_normal": None, "p95": None}
    avg = mean(data)
    deviation = stdev(data) if len(data) > 1 else 0.0
    half_width = 1.96 * deviation / np.sqrt(len(data)) if len(data) > 1 else 0.0
    return {
        "n": len(data),
        "mean": avg,
        "std": deviation,
        "ci95_normal": [avg - half_width, avg + half_width],
        "p95": float(np.percentile(data, 95)),
        "note": "Normal-approximation CI; interpret cautiously for small n.",
    }


def _shared_oracle(config: Mapping[str, Any], root: Path, seed: int) -> dict[str, Any]:
    """Evaluate a fixed independent Extra Trees reference on validation only."""
    dataset_path = resolve_repo_path(config["dataset"]["path"], root)
    frame, report = load_and_validate_registered_dataset(config["dataset"], dataset_path=dataset_path)
    split = split_dataset(
        frame,
        target_column=config["dataset"]["target_column"],
        train_size=float(config["split"]["train_size"]),
        validation_size=float(config["split"]["validation_size"]),
        test_size=float(config["split"]["test_size"]),
        random_state=seed,
    )
    prepared = fit_transform_splits(split, excluded_features=config["dataset"].get("excluded_features", []))
    model = ExtraTreesClassifier(n_estimators=100, random_state=seed + 10_000, n_jobs=1)
    model.fit(prepared.X_train, prepared.y_train)
    probabilities = model.predict_proba(prepared.X_val)
    metrics = evaluate_classification(
        prepared.y_val,
        model.predict(prepared.X_val),
        probabilities,
        score_labels=model.classes_.tolist(),
        positive_label="yes",
    )
    return {
        "method": "fixed_extra_trees_validation_oracle",
        "seed": seed,
        "dataset_rows": len(frame),
        "validation_roc_auc": metrics["roc_auc"],
        "validation_metrics": metrics,
        "schema_valid": report.is_valid,
        "test_partition_used": False,
    }


def _history_regret(path: str | Path, oracle_score: float, *, full_fidelity_only: bool) -> dict[str, Any] | None:
    history = pd.read_json(path).to_dict(orient="records")
    if full_fidelity_only:
        history = [
            item for item in history
            if float((item.get("fidelity") or {}).get("training_fraction", 0.0)) == 1.0
        ]
    history = [item for item in history if item.get("validation_score") is not None]
    if not history:
        return None
    return calculate_search_regret(history, reference_score=oracle_score, objective="maximize").to_dict()


def _condition_metrics(result: Mapping[str, Any], config: Mapping[str, Any], root: Path, seed: int) -> dict[str, Any]:
    """Report only genuine slices available in the configured raw dataset."""
    dataset_path = resolve_repo_path(config["dataset"]["path"], root)
    frame, _ = load_and_validate_registered_dataset(config["dataset"], dataset_path=dataset_path)
    split = split_dataset(
        frame,
        target_column=config["dataset"]["target_column"],
        train_size=float(config["split"]["train_size"]),
        validation_size=float(config["split"]["validation_size"]),
        test_size=float(config["split"]["test_size"]),
        random_state=seed,
    )
    predictions = pd.read_csv(result["paths"]["predictions"])
    slices: dict[str, Any] = {}
    for column in ("job", "contact", "month"):
        if column not in split.X_test.columns:
            continue
        groups: dict[str, Any] = {}
        for value, indices in split.X_test.groupby(column, dropna=False).groups.items():
            positions = list(split.X_test.index.get_indexer(indices))
            if len(positions) < 30:
                continue
            subset = predictions.iloc[positions]
            groups[str(value)] = evaluate_classification(
                subset["true_label"],
                subset["predicted_label"],
                subset["probability_yes"],
                positive_label="yes",
            )
        slices[column] = groups
    return {"minimum_slice_support": 30, "slices": slices}


def _assert_comparable(o2: Mapping[str, Any], o3: Mapping[str, Any], seed: int, budget: float) -> None:
    if o2["summary"]["budget"] != budget or o3["summary"]["budget"] != budget:
        raise AcceptanceComparisonError("O2 and O3 budgets differ; comparison rejected.")
    if o2["summary"]["seed"] != seed or o3["summary"]["seed"] != seed:
        raise AcceptanceComparisonError("O2 and O3 seeds differ; comparison rejected.")
    if o2["manifest"]["dataset"]["sha256"] != o3["manifest"]["dataset"]["sha256"]:
        raise AcceptanceComparisonError("Dataset fingerprints differ; comparison rejected.")


def _run_ablation(config: Mapping[str, Any], root: Path, *, seed: int, budget: float, candidates: int) -> dict[str, Any]:
    variants = {
        "full_o3": {},
        "without_multifidelity": {"min_fidelity": 1.0, "max_fidelity": 1.0},
        "without_early_stopping": {"early_stopping": False},
        "without_resource_aware_selection": {"strategy": "best_quality"},
        "without_pareto_constraints": {"constraints": {}},
    }
    results: dict[str, Any] = {}
    for name, overrides in variants.items():
        variant = deepcopy(config)
        variant.setdefault("multifidelity", {}).update(overrides)
        try:
            outcome = run_multifidelity_experiment(
                variant, repo_root=root, budget_seconds=budget, seed=seed, n_initial_candidates=candidates
            )
            results[name] = {"status": "completed", "summary": outcome["summary"], "paths": outcome["paths"]}
        except RuntimeError as exc:
            results[name] = {"status": "abstained_or_incomplete", "reason": str(exc)}
    return results


def run_acceptance_campaign(
    *,
    repo_root: str | Path = ".",
    seeds: Iterable[int] = (41, 42, 43),
    budget_seconds: float = 30.0,
    n_initial_candidates: int = 4,
    run_ablations: bool = True,
) -> dict[str, Any]:
    """Run efficient repeated O2/O3 evidence collection and write one package."""
    root = Path(repo_root).resolve()
    baseline_config = load_config(root / "configs" / "baseline.yaml")
    candidate_config = load_config(root / "configs" / "multifidelity.yaml")
    # Existing single-run pipelines already produce rich plots.  The repeated
    # campaign prioritises independent evidence over duplicate visual files.
    baseline_config["results"]["save_plots"] = False
    candidate_config["results"]["save_plots"] = False
    seed_list = [int(seed) for seed in seeds]
    if not seed_list or budget_seconds <= 0 or n_initial_candidates < 1:
        raise ValueError("seeds, budget_seconds, and n_initial_candidates must be positive.")

    pairs: list[dict[str, Any]] = []
    for seed in seed_list:
        o2 = run_baseline_experiment(
            deepcopy(baseline_config), repo_root=root, budget_seconds=budget_seconds, seed=seed, verbose=0
        )
        try:
            o3 = run_multifidelity_experiment(
                deepcopy(candidate_config), repo_root=root, budget_seconds=budget_seconds,
                seed=seed, n_initial_candidates=n_initial_candidates,
            )
            _assert_comparable(o2, o3, seed, budget_seconds)
            oracle = _shared_oracle(candidate_config, root, seed)
            pairs.append(
                {
                    "seed": seed,
                    "status": "comparable",
                    "o2": o2,
                    "o3": o3,
                    "oracle": oracle,
                    "o2_regret": _history_regret(o2["paths"]["search_history"], oracle["validation_roc_auc"], full_fidelity_only=False),
                    "o3_regret": _history_regret(o3["paths"]["search_history"], oracle["validation_roc_auc"], full_fidelity_only=True),
                    "o2_condition_metrics": _condition_metrics(o2, baseline_config, root, seed),
                    "o3_condition_metrics": _condition_metrics(o3, candidate_config, root, seed),
                }
            )
        except (RuntimeError, AcceptanceComparisonError) as exc:
            pairs.append({"seed": seed, "status": "incomplete_or_noncomparable", "o2": o2, "reason": str(exc)})

    comparable = [pair for pair in pairs if pair["status"] == "comparable"]
    o2_summaries = [pair["o2"]["summary"] for pair in comparable]
    o3_summaries = [pair["o3"]["summary"] for pair in comparable]
    o2_auc = _summary_stats(item["test_roc_auc"] for item in o2_summaries)
    o3_auc = _summary_stats(item["test_roc_auc"] for item in o3_summaries)
    o2_ece = _summary_stats(item["calibration_error"] for item in o2_summaries)
    o3_ece = _summary_stats(item["calibration_error"] for item in o3_summaries)
    o2_time = _summary_stats(item["runtime"] for item in o2_summaries)
    o3_time = _summary_stats(item["runtime"] for item in o3_summaries)
    o2_regret = _summary_stats(pair["o2_regret"]["final_regret"] for pair in comparable if pair["o2_regret"])
    o3_regret = _summary_stats(pair["o3_regret"]["final_regret"] for pair in comparable if pair["o3_regret"])
    o2_stability = selection_stability([item["model"] for item in o2_summaries], selection_key="model").to_dict() if o2_summaries else None
    o3_stability = selection_stability([item["model"] for item in o3_summaries], selection_key="model").to_dict() if o3_summaries else None

    summary = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "protocol": {"seeds": seed_list, "budget_seconds": budget_seconds, "n_initial_candidates": n_initial_candidates, "test_set_policy": "Each run selects using validation only; held-out test is evaluated after selection."},
        "pairs": pairs,
        "statistics": {"o2_test_roc_auc": o2_auc, "o3_test_roc_auc": o3_auc, "o2_ece": o2_ece, "o3_ece": o3_ece, "o2_runtime": o2_time, "o3_runtime": o3_time, "o2_shared_oracle_regret": o2_regret, "o3_shared_oracle_regret": o3_regret, "o2_selection_stability": o2_stability, "o3_selection_stability": o3_stability},
        "ablations": _run_ablation(candidate_config, root, seed=seed_list[0], budget=budget_seconds, candidates=n_initial_candidates) if run_ablations else {"status": "not_run"},
    }
    output = root / "results" / "acceptance" / f"acceptance_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(output, summary)
    summary["output_path"] = str(output)
    return summary
