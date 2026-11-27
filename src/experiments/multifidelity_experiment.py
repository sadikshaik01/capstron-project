"""End-to-end Multi-Fidelity Optimization & Constrained Selection Experiment Runner.

Orchestrates the complete Review-3 proposed pipeline:
1. Validates and preprocesses data with zero test leakage.
2. Runs Successive Halving multi-fidelity search with early stopping.
3. Evaluates Pareto trade-offs (quality vs. runtime vs. resource cost).
4. Conducts constrained selection and rejection auditing.
5. Performs permutation explainability and validation-derived threshold optimization.
6. Evaluates the selected pipeline strictly once on the held-out test split.
7. Persists comprehensive, reproducible experimental artifacts.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from copy import deepcopy
from typing import Any, Callable, Mapping, Optional, Sequence
import uuid

import numpy as np
import pandas as pd

from src.data.registry import build_dataset_manifest, build_split_manifest, load_and_validate_registered_dataset
from src.data.preprocessing import fit_transform_splits
from src.data.splitter import split_dataset
from src.experiments.artifacts import (
    create_artifact_paths,
    create_multifidelity_plots,
    save_model,
    save_predictions,
    to_jsonable,
    write_json,
)
from src.experiments.config import (
    collect_software_metadata,
    create_experiment_id,
    load_config,
    resolve_repo_path,
    validate_config,
)
from src.experiments.explainability import (
    compute_permutation_feature_importance,
    compute_local_feature_ablation,
    generate_explainable_selection_report,
    optimize_decision_threshold,
)
from src.experiments.evidence import resolve_evaluation_evidence
from src.experiments.telemetry import hardware_fingerprint
from src.metrics.calibration import compute_expected_calibration_error
from src.metrics.classification import evaluate_classification
from src.metrics.regret import calculate_search_regret, quality_under_budget
from src.metrics.slices import evaluate_condition_slices
from src.optimization.interfaces import SearchBudget
from src.optimization.pareto import (
    ModelCandidate,
    compute_energy_carbon_proxy,
    constrained_pareto_selection,
)
from src.optimization.space import create_estimator_from_config
from src.optimization.successive_halving import SuccessiveHalvingController

logger = logging.getLogger("experiments.multifidelity")


def run_multifidelity_experiment(
    config_input: str | Path | Mapping[str, Any] = "configs/multifidelity.yaml",
    *,
    repo_root: str | Path = ".",
    budget_seconds: Optional[float] = None,
    seed: Optional[int] = None,
    n_initial_candidates: Optional[int] = None,
    growth_factor: Optional[float] = None,
    min_fidelity: Optional[float] = None,
    estimator_list: Optional[Sequence[str]] = None,
    selection_strategy: Optional[str] = None,
    cost_metric: Optional[str] = None,
    min_finalists: Optional[int] = None,
    constraints: Optional[Mapping[str, Any]] = None,
    progress_callback: Optional[Callable[[Mapping[str, Any]], None]] = None,
    verbose: int = 1,
) -> dict[str, Any]:
    """Execute the full reproducible O3 Multi-Fidelity Optimization experiment."""
    root_path = Path(repo_root).resolve()

    # 1. Load configuration
    if isinstance(config_input, (str, Path)):
        config_path = resolve_repo_path(config_input, root_path)
        cfg = load_config(config_path)
    else:
        cfg = deepcopy(dict(config_input))

    mf_cfg = cfg.get("multifidelity", {})
    base_cfg = cfg.get("baseline", {})
    validate_config(cfg)

    # Resolve settings with CLI override precedence > multifidelity section > baseline fallback
    time_budget = float(
        budget_seconds
        if budget_seconds is not None
        else (mf_cfg.get("time_budget_seconds") or base_cfg.get("time_budget_seconds", 60.0))
    )
    random_seed = int(
        seed
        if seed is not None
        else (cfg.get("split", {}).get("seed", 42))
    )
    num_candidates = int(
        n_initial_candidates
        if n_initial_candidates is not None
        else mf_cfg.get("n_initial_candidates", 12)
    )
    eta = float(
        growth_factor
        if growth_factor is not None
        else mf_cfg.get("growth_factor", 2.0)
    )
    min_fid = float(
        min_fidelity
        if min_fidelity is not None
        else mf_cfg.get("min_fidelity", 0.125)
    )
    max_fid = float(mf_cfg.get("max_fidelity", 1.0))
    sel_strategy = str(
        selection_strategy
        if selection_strategy is not None
        else (mf_cfg.get("strategy") or mf_cfg.get("selection_strategy", "knee_point"))
    )
    requested_cost_metric = str(
        cost_metric
        if cost_metric is not None
        else mf_cfg.get("cost_metric", "wall_clock_seconds")
    )
    finalists_min = int(
        min_finalists
        if min_finalists is not None
        else mf_cfg.get("min_finalists", 1)
    )
    estimators = list(
        estimator_list
        or mf_cfg.get("estimator_list")
        or base_cfg.get("estimator_list", ["rf", "extra_tree", "lrl1", "lrl2"])
    )
    target_metric = str(
        mf_cfg.get("metric")
        or base_cfg.get("metric", "roc_auc")
    )
    excluded_features = list(cfg.get("dataset", {}).get("excluded_features", ["duration"]))
    active_constraints = dict(
        constraints
        if constraints is not None
        else mf_cfg.get("constraints", {})
    )
    n_jobs = int(mf_cfg.get("n_jobs", 1))
    sustainability = dict(cfg.get("sustainability", {}))

    # Persist the *resolved* command-line settings, not merely the values that
    # happened to be present in the YAML before overrides were applied.
    cfg.setdefault("split", {})["seed"] = random_seed
    resolved_mf = cfg.setdefault("multifidelity", {})
    resolved_mf.update({
        "time_budget_seconds": time_budget,
        "n_initial_candidates": num_candidates,
        "growth_factor": eta,
        "min_fidelity": min_fid,
        "max_fidelity": max_fid,
        "strategy": sel_strategy,
        "cost_metric": requested_cost_metric,
        "min_finalists": finalists_min,
        "estimator_list": estimators,
        "metric": target_metric,
        "n_jobs": n_jobs,
        "constraints": active_constraints,
    })
    mf_cfg = resolved_mf

    # Experiment identifier
    cfg.setdefault("project", {})["experiment_prefix"] = "o3_multifidelity"
    exp_id = create_experiment_id(cfg)
    results_root = resolve_repo_path(cfg["results"]["root_dir"], root_path)
    paths = create_artifact_paths(results_root, exp_id)

    logger.info("Starting O3 Multi-Fidelity experiment %s with budget %.1fs (candidates=%d, eta=%.1f)", exp_id, time_budget, num_candidates, eta)

    # 2. Load dataset
    raw_data_rel = cfg["dataset"]["path"]
    dataset_file = resolve_repo_path(raw_data_rel, root_path)
    delimiter = str(cfg["dataset"].get("delimiter", ";"))
    target_col = str(cfg["dataset"].get("target_column", "y"))

    df, val_report = load_and_validate_registered_dataset(
        cfg["dataset"], dataset_path=dataset_file
    )

    # 4. Create 64/16/20 Stratified Split
    train_size = float(cfg["split"]["train_size"])
    validation_size = float(cfg["split"]["validation_size"])
    test_size = float(cfg["split"]["test_size"])

    split = split_dataset(
        df,
        target_column=target_col,
        train_size=train_size,
        validation_size=validation_size,
        test_size=test_size,
        random_state=random_seed,
    )
    split.assert_no_overlap()
    split.assert_target_is_excluded()

    # 5. Preprocess features (fit strictly on train)
    scale_numeric = bool(cfg.get("preprocessing", {}).get("scale_numeric", False))
    prepared = fit_transform_splits(
        split,
        excluded_features=excluded_features,
        scale_numeric=scale_numeric,
    )

    dataset_manifest = build_dataset_manifest(
        df, val_report, cfg["dataset"], dataset_path=dataset_file
    )
    split_manifest = build_split_manifest(
        dataset_sha256=dataset_manifest["sha256"],
        target_column=target_col,
        train_indices=split.train_indices,
        validation_indices=split.validation_indices,
        test_indices=split.test_indices,
        train_size=train_size,
        validation_size=validation_size,
        test_size=test_size,
        seed=random_seed,
    )
    evidence = resolve_evaluation_evidence(
        cfg.get("evaluation"), repo_root=root_path, split_manifest=split_manifest
    )
    resource_boundary = {
        "name": "search_fit_only_v1",
        "included": ["candidate fitting", "validation scoring", "per-candidate CPU/memory telemetry"],
        "excluded": ["selected-model refit", "final metric calculation", "explainability", "plot creation", "artifact serialization"],
        "hardware_fingerprint": hardware_fingerprint(),
    }

    # 6. Run Successive Halving Multi-Fidelity Optimizer
    controller = SuccessiveHalvingController(
        X_train=prepared.X_train,
        y_train=prepared.y_train,
        X_val=prepared.X_val,
        y_val=prepared.y_val,
        min_fidelity=min_fid,
        max_fidelity=max_fid,
        growth_factor=eta,
        n_initial_candidates=num_candidates,
        estimator_list=estimators,
        metric=target_metric,
        random_state=random_seed,
        n_jobs=n_jobs,
        early_stopping=bool(mf_cfg.get("early_stopping", True)),
        min_finalists=finalists_min,
        progress_callback=progress_callback,
    )

    search_budget = SearchBudget(wall_clock_seconds=time_budget)
    search_result = controller.run(search_budget)

    # Only full-fidelity completed candidates may be compared or selected.
    # Partial-rung scores are useful pruning evidence, never final-model evidence.
    if search_result.status != "completed":
        write_json(
            paths["manifest"],
            {
                "experiment_id": exp_id,
                "pipeline": "O3_MultiFidelity_Pareto",
                "status": search_result.status,
                "configuration": cfg,
                "dataset": dataset_manifest,
                "split_manifest": split_manifest,
                "evidence": evidence,
                "resource_boundary": resource_boundary,
                "budget_consumed": dict(search_result.budget_consumed),
                "recovery_guidance": "Increase the budget or reduce the configured search space; do not select a partial-fidelity candidate.",
            },
        )
        raise RuntimeError(
            "O3 search ended before a full-fidelity candidate completed; no model was selected. "
            "Increase the budget or reduce the configured search space."
        )

    # 7. Convert full-fidelity evaluations to ModelCandidates with cumulative cost.
    model_candidates: list[ModelCandidate] = []
    by_candidate: dict[str, list[Any]] = {}

    for ev in search_result.evaluations:
        by_candidate.setdefault(ev.candidate_id, []).append(ev)

    energy_metadata: dict[str, Any] | None = None
    total_proxy_joules = 0.0
    total_proxy_carbon = 0.0
    has_proxy_carbon = True
    for cand_id, ev_list in by_candidate.items():
        final_evaluations = [
            ev for ev in ev_list
            if ev.fidelity.get("training_fraction") == search_result.final_fidelity
            and ev.resource_measurements.get("status") == "COMPLETED"
            and ev.validation_score is not None
        ]
        if not final_evaluations:
            continue
        best_ev = final_evaluations[0]
        rm = best_ev.resource_measurements

        cumulative_runtime = sum(ev.elapsed_seconds for ev in ev_list)
        weighted_cpu = sum(
            ev.elapsed_seconds * float(ev.resource_measurements.get("mean_cpu_percent", 0.0))
            for ev in ev_list
        ) / cumulative_runtime if cumulative_runtime else 0.0
        j_est, co2_est, energy_metadata = compute_energy_carbon_proxy(
            runtime_seconds=cumulative_runtime,
            mean_cpu_percent=weighted_cpu,
            grid_carbon_intensity_g_per_kwh=sustainability.get("carbon_intensity_g_per_kwh"),
            carbon_intensity_source=sustainability.get("carbon_intensity_source"),
            carbon_intensity_region=sustainability.get("carbon_intensity_region"),
            carbon_intensity_timestamp=sustainability.get("carbon_intensity_timestamp"),
        )
        total_proxy_joules += j_est
        if co2_est is None:
            has_proxy_carbon = False
        else:
            total_proxy_carbon += co2_est

        model_candidates.append(
            ModelCandidate(
                candidate_id=cand_id,
                estimator_name=rm.get("estimator_name", "unknown"),
                hyperparameters=rm.get("hyperparameters", {}),
                quality_scores={
                    "roc_auc": best_ev.validation_score or 0.0,
                    "pr_auc": rm.get("pr_auc") or 0.0,
                    "f1": rm.get("f1") or 0.0,
                    "ece": rm.get("ece"),
                },
                cost_measurements={
                    "wall_clock_seconds": cumulative_runtime,
                    "mean_cpu_percent": weighted_cpu,
                    "peak_memory_mb": max(float(ev.resource_measurements.get("peak_memory_mb", 0.0)) for ev in ev_list),
                    "energy_proxy_joules": j_est,
                    **({"carbon_proxy_grams": co2_est} if co2_est is not None else {}),
                },
                energy_proxy_joules=j_est,
                carbon_proxy_grams=co2_est,
                fidelity=best_ev.fidelity,
            )
        )

    total_evaluations = len(search_result.evaluations)
    energy_accounting = {
        **(energy_metadata or {}),
        "resource_boundary": resource_boundary["name"],
        "total_joules": round(total_proxy_joules, 6),
        "per_candidate_joules": (round(total_proxy_joules / total_evaluations, 6) if total_evaluations else None),
        "total_carbon_grams": (round(total_proxy_carbon, 9) if has_proxy_carbon else None),
        "per_candidate_carbon_grams": (round(total_proxy_carbon / total_evaluations, 9) if has_proxy_carbon and total_evaluations else None),
        "candidate_count": total_evaluations,
        "notes": "Software/TDP estimates only; direct electricity counters are not available for this search boundary unless explicitly recorded.",
    }

    # 8. Constrained Pareto Model Selection (with honest carbon-normalised fallback if unavailable)
    active_cost_metric = requested_cost_metric
    carbon_selection_status = "not_requested"
    if requested_cost_metric == "carbon_proxy_grams":
        if all(c.carbon_proxy_grams is not None for c in model_candidates):
            carbon_selection_status = "active_proxy_normalised"
        else:
            carbon_selection_status = "unavailable_missing_grid_intensity_fallback_wall_clock"
            active_cost_metric = "wall_clock_seconds"
            logger.warning(
                "Carbon-normalised selection requested, but grid_carbon_intensity_g_per_kwh is unavailable; "
                "falling back to wall_clock_seconds."
            )
    elif requested_cost_metric == "energy_proxy_joules":
        carbon_selection_status = "energy_proxy_normalised"

    pareto_res = constrained_pareto_selection(
        candidates=model_candidates,
        constraints=active_constraints,
        strategy=sel_strategy,
        quality_metric=target_metric,
        cost_metric=active_cost_metric,
    )

    selected_cand = pareto_res.selected_candidate
    if not selected_cand:
        raise RuntimeError(
            "No full-fidelity candidate satisfied the hard constraints; the system abstained "
            "instead of selecting an infeasible model."
        )

    # Retrieve or refit selected model on full training set
    winning_config = next(c for c in controller.candidate_configs if c.candidate_id == selected_cand.candidate_id)
    # Preserve the declared envelope for the final refit as well; using -1 here
    # would silently invalidate a serial O2/O3 comparison.
    final_estimator = create_estimator_from_config(winning_config, n_jobs=n_jobs)
    final_estimator.fit(prepared.X_train, prepared.y_train)

    # 9. Evaluate on Validation Set
    val_preds = final_estimator.predict(prepared.X_val)
    val_probs = final_estimator.predict_proba(prepared.X_val)
    val_classes = final_estimator.classes_.tolist()
    pos_label = "yes" if "yes" in val_classes else val_classes[-1]
    val_metrics = evaluate_classification(
        y_true=prepared.y_val,
        y_pred=val_preds,
        y_score=val_probs,
        score_labels=val_classes,
        positive_label=pos_label,
    )

    # 10. Evaluate on Held-out Test Set (strictly once)
    test_preds = final_estimator.predict(prepared.X_test)
    test_probs = final_estimator.predict_proba(prepared.X_test)
    test_metrics = evaluate_classification(
        y_true=prepared.y_test,
        y_pred=test_preds,
        y_score=test_probs,
        score_labels=val_classes,
        positive_label=pos_label,
    )

    pos_idx = val_classes.index(pos_label)
    test_pos_scores = test_probs[:, pos_idx]
    val_pos_scores = val_probs[:, pos_idx]

    # Condition-wise demographic/operational slices on held-out test split
    raw_test_df = pd.concat([split.X_test, split.y_test], axis=1)
    condition_slices = evaluate_condition_slices(
        raw_test_df,
        split.y_test,
        test_pos_scores,
        threshold=0.5,
    )

    # Calibration error
    cal_result = compute_expected_calibration_error(
        y_true=prepared.y_test,
        probabilities=test_pos_scores,
        positive_label=pos_label,
        n_bins=10,
    )

    # 11. Permutation Feature Importance & Threshold Optimization
    feat_imp = compute_permutation_feature_importance(
        model=final_estimator,
        X_val=prepared.X_val,
        y_val=prepared.y_val,
        feature_names=list(prepared.feature_names_out),
        scoring="roc_auc",
        n_repeats=5,
        random_state=random_seed,
        n_jobs=n_jobs,
    )

    thresh_analysis = optimize_decision_threshold(
        y_true=prepared.y_val,
        y_probs=val_pos_scores,
        metric="f1",
        positive_label="yes",
    )
    local_explanation = compute_local_feature_ablation(
        final_estimator,
        prepared.X_val,
        prepared.feature_names_out,
        row_index=0,
        positive_label=pos_label,
    )

    # Evaluate test performance with optimal threshold
    optimal_thresh = thresh_analysis["optimal_threshold"]
    test_optimal_preds = np.where(test_pos_scores >= optimal_thresh, "yes", "no")
    test_optimal_metrics = evaluate_classification(
        y_true=prepared.y_test,
        y_pred=test_optimal_preds,
        y_score=test_probs,
        score_labels=val_classes,
        positive_label="yes",
    )

    # 12. Explainable selection report
    explainability_report = generate_explainable_selection_report(
        pareto_result=pareto_res,
        feature_importance_report=feat_imp,
        threshold_report=thresh_analysis,
        local_explanation=local_explanation,
    )

    # 13. Search History & Regret
    search_history = []
    cumulative_time = 0.0
    for idx, ev in enumerate(search_result.evaluations, start=1):
        cumulative_time += ev.elapsed_seconds
        search_history.append(
            {
                "trial": idx,
                "candidate_id": ev.candidate_id,
                "elapsed_seconds": round(cumulative_time, 4),
                "validation_score": ev.validation_score,
                "fidelity": ev.fidelity,
                "status": ev.resource_measurements.get("status", "EVALUATED"),
            }
        )

    regret_res = calculate_search_regret(
        [h for h in search_history if h["validation_score"] is not None],
        objective="maximize",
    )

    # 14. Persist Artifacts
    # Save Model Bundle
    model_bundle = {
        "estimator": final_estimator,
        "selected_candidate_id": selected_cand.candidate_id,
        "estimator_name": selected_cand.estimator_name,
        "hyperparameters": selected_cand.hyperparameters,
        "classes": val_classes,
        "preprocessor": prepared.preprocessor,
        "feature_names_in": list(prepared.input_features),
        "feature_names_out": list(prepared.feature_names_out),
        "optimal_decision_threshold": optimal_thresh,
    }
    save_model(paths["model"], model_bundle)

    # Save Predictions CSV
    pred_df = pd.DataFrame(
        {
            "true_label": prepared.y_test.values,
            "predicted_label": test_preds,
            "predicted_label_optimal_threshold": test_optimal_preds,
            "probability_no": test_probs[:, val_classes.index("no")],
            "probability_yes": test_pos_scores,
        }
    )
    save_predictions(paths["predictions"], pred_df)

    # Save Metrics JSON
    compiled_metrics = {
        "experiment_id": exp_id,
        "algorithm": "SuccessiveHalving_MultiFidelity",
        "selected_candidate": selected_cand.to_dict(),
        "selection_strategy": sel_strategy,
        "requested_cost_metric": requested_cost_metric,
        "active_cost_metric": active_cost_metric,
        "carbon_normalised_status": carbon_selection_status,
        "validation_metrics": val_metrics,
        "test_metrics_default_threshold": test_metrics,
        "test_metrics_optimal_threshold": test_optimal_metrics,
        "calibration": cal_result.to_dict(),
        "condition_slices": condition_slices,
        "search_regret": regret_res.to_dict(),
        "explainability": explainability_report,
        "pareto_summary": {
            "frontier_size": len(pareto_res.pareto_frontier),
            "frontier_candidates": [c.candidate_id for c in pareto_res.pareto_frontier],
            "all_candidates": [c.to_dict() for c in pareto_res.all_candidates],
            "selected_candidate_id": selected_cand.candidate_id if selected_cand else None,
            "selection_rationale": pareto_res.selection_rationale,
            "cost_metric": active_cost_metric,
            "feasibility_audit": pareto_res.feasibility_audit,
        },
        "budget_consumed": search_result.budget_consumed,
        "energy_accounting": energy_accounting,
        "evaluation_evidence": evidence,
    }
    write_json(paths["metrics"], compiled_metrics)
    write_json(paths["search_history"], search_history)

    # Save Manifest JSON
    manifest = {
        "experiment_id": exp_id,
        "pipeline": "O3_MultiFidelity_Pareto",
        "configuration": cfg,
        "software": collect_software_metadata(),
        "dataset": dataset_manifest,
        "split_manifest": split_manifest,
        "evidence": evidence,
        "resource_boundary": resource_boundary,
        "energy_carbon": energy_accounting,
        "search_status": search_result.status,
        "artifacts": {k: str(v) for k, v in paths.items()},
    }
    write_json(paths["manifest"], manifest)

    # Save Diagnostic Plots
    saved_plots = []
    if bool(cfg.get("results", {}).get("save_plots", True)):
        saved_plots = create_multifidelity_plots(
            output_dir=paths["plots"],
            test_metrics=test_metrics,
            test_metrics_optimal=test_optimal_metrics,
            y_true=prepared.y_test,
            positive_scores=test_pos_scores,
            calibration_data=cal_result.to_dict(),
            feature_importance=feat_imp,
            pareto_candidates=pareto_res.all_candidates,
            frontier_ids=[c.candidate_id for c in pareto_res.pareto_frontier],
            selected_id=selected_cand.candidate_id,
            search_history=search_history,
            positive_label=pos_label,
            optimal_threshold=optimal_thresh,
        )

    # 15. Append to experiments_summary.csv and .json
    summary_record = {
        "experiment_id": exp_id,
        "dataset": "bank-marketing",
        "task": "multifidelity_pareto_optimization",
        "seed": random_seed,
        "budget": time_budget,
        "model": selected_cand.estimator_name,
        "hyperparameters": json.dumps(selected_cand.hyperparameters),
        "validation_score": round(val_metrics["roc_auc"], 5),
        "test_accuracy": round(test_metrics["accuracy"], 5),
        "test_precision": round(test_metrics["precision"], 5),
        "test_recall": round(test_metrics["recall"], 5),
        "test_f1": round(test_metrics["f1"], 5),
        "test_roc_auc": round(test_metrics["roc_auc"], 5),
        "test_recall_optimal_thresh": round(test_optimal_metrics["recall"], 5),
        "test_f1_optimal_thresh": round(test_optimal_metrics["f1"], 5),
        "calibration_error": round(cal_result.expected_calibration_error, 5),
        "runtime": round(search_result.budget_consumed["wall_clock_seconds"], 3),
        "cpu_usage": round(selected_cand.cost_measurements.get("mean_cpu_percent", 0.0), 2),
        "memory_usage": round(selected_cand.cost_measurements.get("peak_memory_mb", 0.0), 2),
        "energy_proxy_joules": energy_accounting["total_joules"],
        "carbon_proxy_grams": energy_accounting["total_carbon_grams"],
        "energy_proxy_per_candidate_joules": energy_accounting["per_candidate_joules"],
        "number_of_trials": len(search_result.evaluations),
    }

    # Append to summary files
    from src.experiments.baseline import append_summary_record
    append_summary_record(results_root, summary_record)

    logger.info(
        "O3 Multi-Fidelity experiment %s finished: model=%s, test_roc_auc=%.4f (recall improved from %.3f to %.3f via optimal threshold %.3f)",
        exp_id,
        selected_cand.estimator_name,
        test_metrics["roc_auc"],
        test_metrics["recall"],
        test_optimal_metrics["recall"],
        optimal_thresh,
    )

    return {
        "experiment_id": exp_id,
        "summary": summary_record,
        "metrics": compiled_metrics,
        "paths": paths,
        "manifest": manifest,
        "plots": [str(p) for p in saved_plots],
    }
