"""O2 Reference AutoML Baseline implementation using FLAML.

This module provides the reproducible reference baseline required for Review-2:
1. Loads and validates the UCI Bank Marketing dataset.
2. Applies leakage-resistant 64/16/20 stratified partitioning.
3. Excludes the post-call ``duration`` leakage feature by default.
4. Fits preprocessing strictly on the training partition.
5. Runs FLAML AutoML using ONLY the training partition for search and the
   hold-out validation partition for model evaluation.
6. Keeps the held-out test partition completely isolated until final evaluation.
7. Measures system resource telemetry (wall-clock, CPU, memory) and provides
   an honest energy abstraction.
8. Logs detailed search history and computes classification, calibration, and
   search regret metrics.
9. Persists all artifacts: models, test predictions, metrics JSON, manifest JSON,
   plots, and summary tables.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence
import uuid

import numpy as np
import pandas as pd
from flaml import AutoML

from src.data.registry import build_dataset_manifest, build_split_manifest, load_and_validate_registered_dataset
from src.data.preprocessing import fit_transform_splits
from src.data.splitter import split_dataset
from src.experiments.artifacts import (
    create_artifact_paths,
    create_baseline_plots,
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
from src.experiments.evidence import resolve_evaluation_evidence
from src.experiments.telemetry import TelemetryTracker, hardware_fingerprint
from src.metrics.calibration import compute_expected_calibration_error, expected_calibration_error
from src.metrics.classification import evaluate_classification
from src.metrics.regret import calculate_search_regret, quality_under_budget
from src.optimization.pareto import compute_energy_carbon_proxy

logger = logging.getLogger("baseline")


def parse_flaml_search_history(log_path: Path, metric: str = "roc_auc") -> list[dict[str, Any]]:
    """Parse FLAML JSON-lines log into a list of structured search points."""
    history: list[dict[str, Any]] = []
    if not log_path.exists():
        return history

    trial_idx = 1
    with log_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue

            # FLAML reports validation_loss. For ROC-AUC, loss = 1.0 - ROC-AUC.
            val_loss = record.get("validation_loss")
            wall_clock = record.get("wall_clock_time")
            learner = record.get("learner")
            config = record.get("config", {})

            if val_loss is not None and wall_clock is not None:
                # Convert loss back to validation score
                if metric == "roc_auc":
                    val_score = 1.0 - float(val_loss)
                else:
                    val_score = -float(val_loss) if val_loss > 0 else float(val_loss)

                history.append(
                    {
                        "trial": trial_idx,
                        "elapsed_seconds": round(float(wall_clock), 4),
                        "validation_score": round(float(val_score), 6),
                        "validation_loss": round(float(val_loss), 6),
                        "learner": str(learner) if learner else "unknown",
                        "config": to_jsonable(config),
                    }
                )
                trial_idx += 1

    return history


def append_summary_record(
    results_root: Path,
    record: dict[str, Any],
) -> None:
    """Append a summary record to both CSV and JSON aggregate files."""
    summary_dir = results_root
    summary_dir.mkdir(parents=True, exist_ok=True)
    csv_path = summary_dir / "experiments_summary.csv"
    json_path = summary_dir / "experiments_summary.json"

    # 1. Update CSV
    df_row = pd.DataFrame([record])
    if csv_path.exists():
        try:
            existing_df = pd.read_csv(csv_path)
            # Avoid duplicate rows for the same experiment_id
            if record["experiment_id"] in existing_df["experiment_id"].values:
                existing_df = existing_df[existing_df["experiment_id"] != record["experiment_id"]]
            updated_df = pd.concat([existing_df, df_row], ignore_index=True)
        except Exception:
            updated_df = df_row
    else:
        updated_df = df_row

    updated_df.to_csv(csv_path, index=False)

    # 2. Update JSON
    records_list = []
    if json_path.exists():
        try:
            with json_path.open("r", encoding="utf-8") as f:
                records_list = json.load(f)
                if not isinstance(records_list, list):
                    records_list = []
        except Exception:
            records_list = []

    records_list = [r for r in records_list if r.get("experiment_id") != record["experiment_id"]]
    records_list.append(record)
    write_json(json_path, records_list)


def run_baseline_experiment(
    config_input: str | Path | Mapping[str, Any] = "configs/baseline.yaml",
    *,
    repo_root: str | Path = ".",
    budget_seconds: Optional[float] = None,
    seed: Optional[int] = None,
    estimator_list: Optional[Sequence[str]] = None,
    verbose: int = 1,
) -> dict[str, Any]:
    """Execute the full reproducible O2 AutoML reference experiment."""
    root_path = Path(repo_root).resolve()

    # 1. Load and prepare configuration
    if isinstance(config_input, (str, Path)):
        config_path = resolve_repo_path(config_input, root_path)
        cfg = load_config(config_path)
    else:
        cfg = dict(config_input)

    # Apply overrides
    if budget_seconds is not None:
        cfg["baseline"]["time_budget_seconds"] = float(budget_seconds)
    if seed is not None:
        cfg["split"]["seed"] = int(seed)
    if estimator_list is not None:
        cfg["baseline"]["estimator_list"] = list(estimator_list)
    validate_config(cfg)

    time_budget = float(cfg["baseline"]["time_budget_seconds"])
    random_seed = int(cfg["split"]["seed"])
    estimators = list(cfg["baseline"]["estimator_list"])
    target_metric = str(cfg["baseline"].get("metric", "roc_auc"))
    excluded_features = list(cfg["dataset"].get("excluded_features", ["duration"]))

    # Experiment paths and metadata
    exp_id = create_experiment_id(cfg)
    results_root = resolve_repo_path(cfg["results"]["root_dir"], root_path)
    paths = create_artifact_paths(results_root, exp_id)

    logger.info("Starting O2 baseline experiment %s with budget %.1fs", exp_id, time_budget)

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

    # 5. Preprocess features (fit ONLY on train)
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
        "included": ["AutoML search/model fitting", "search-time CPU and memory telemetry"],
        "excluded": ["final metric calculation", "plot creation", "artifact serialization", "prediction serving"],
        "hardware_fingerprint": hardware_fingerprint(),
    }

    # 6. Initialize FLAML AutoML and Resource Telemetry
    # Note: Search evaluates only on X_val, y_val. The test set X_test is STRICTLY isolated.
    automl = AutoML()
    flaml_settings = {
        "time_budget": time_budget,
        "metric": target_metric,
        "task": "classification",
        "estimator_list": estimators,
        "eval_method": "holdout",
        "X_val": prepared.X_val,
        "y_val": prepared.y_val,
        "seed": random_seed,
        "log_file_name": str(paths["flaml_log"]),
        "verbose": verbose,
    }
    # Serial execution is the portable, reproducible default.  Parallel joblib
    # workers can require a writable shared temp directory that is unavailable
    # in locked-down deployments; callers may explicitly opt into another value.
    flaml_settings["n_jobs"] = int(cfg["baseline"].get("n_jobs", 1))

    telemetry_tracker = TelemetryTracker(sample_interval_seconds=0.25)
    telemetry_tracker.start()

    try:
        automl.fit(
            X_train=prepared.X_train,
            y_train=prepared.y_train,
            **flaml_settings,
        )
    finally:
        telemetry = telemetry_tracker.stop()

    sustainability = dict(cfg.get("sustainability", {}))
    proxy_joules, proxy_carbon_grams, proxy_metadata = compute_energy_carbon_proxy(
        runtime_seconds=telemetry.wall_clock_seconds,
        mean_cpu_percent=telemetry.mean_cpu_percent,
        logical_cpu_count=telemetry.cpu_count_logical,
        grid_carbon_intensity_g_per_kwh=sustainability.get("carbon_intensity_g_per_kwh"),
        carbon_intensity_source=sustainability.get("carbon_intensity_source"),
        carbon_intensity_region=sustainability.get("carbon_intensity_region"),
        carbon_intensity_timestamp=sustainability.get("carbon_intensity_timestamp"),
    )

    # 7. Extract Search History
    search_history = parse_flaml_search_history(paths["flaml_log"], metric=target_metric)
    trial_count = len(search_history)
    best_estimator_name = str(automl.best_estimator)
    best_loss = float(automl.best_loss) if automl.best_loss is not None else None
    best_val_score = 1.0 - best_loss if (best_loss is not None and target_metric == "roc_auc") else best_loss
    best_config = to_jsonable(automl.best_config)

    energy_accounting = {
        **proxy_metadata,
        "resource_boundary": resource_boundary["name"],
        "total_joules": proxy_joules,
        "per_candidate_joules": (round(proxy_joules / trial_count, 6) if trial_count else None),
        "total_carbon_grams": proxy_carbon_grams,
        "per_candidate_carbon_grams": (round(proxy_carbon_grams / trial_count, 9) if proxy_carbon_grams is not None and trial_count else None),
        "candidate_count": trial_count,
        "direct_energy": telemetry.energy.to_dict(),
        "notes": "KPI energy comparison uses the explicitly labelled TDP CPU proxy unless both methods expose a comparable direct meter.",
    }

    write_json(paths["search_history"], search_history)

    # 8. Evaluate on Held-out Validation Split
    val_preds = automl.predict(prepared.X_val)
    val_probs = automl.predict_proba(prepared.X_val)
    val_metrics = evaluate_classification(
        y_true=prepared.y_val,
        y_pred=val_preds,
        y_score=val_probs,
        score_labels=automl.classes_.tolist(),
        positive_label="yes",
    )

    # 9. Evaluate on Held-out Test Split (Reserved strictly for final evaluation)
    test_preds = automl.predict(prepared.X_test)
    test_probs = automl.predict_proba(prepared.X_test)
    test_metrics = evaluate_classification(
        y_true=prepared.y_test,
        y_pred=test_preds,
        y_score=test_probs,
        score_labels=automl.classes_.tolist(),
        positive_label="yes",
    )

    # Extract test positive probabilities for calibration
    pos_idx = list(automl.classes_).index("yes")
    test_pos_scores = test_probs[:, pos_idx]
    cal_result = compute_expected_calibration_error(
        y_true=prepared.y_test,
        probabilities=test_pos_scores,
        positive_label="yes",
        n_bins=10,
    )

    # 10. Project Metrics: Quality under budget & Search regret
    regret_result = None
    qub_score = None
    if search_history:
        regret_result = calculate_search_regret(search_history, objective="maximize")
        qub = quality_under_budget(search_history, budget_seconds=time_budget)
        qub_score = qub.quality

    # 11. Save Test Predictions CSV
    pred_df = pd.DataFrame(
        {
            "true_label": prepared.y_test.values,
            "predicted_label": test_preds,
            "probability_no": test_probs[:, list(automl.classes_).index("no")],
            "probability_yes": test_pos_scores,
        }
    )
    save_predictions(paths["predictions"], pred_df)

    # 12. Save Trained Model Bundle
    model_bundle = {
        "automl_estimator": automl.model.estimator if hasattr(automl, "model") and hasattr(automl.model, "estimator") else None,
        "selected_model_name": best_estimator_name,
        "best_hyperparameters": best_config,
        "best_validation_loss": best_loss,
        "best_validation_score": best_val_score,
        "classes": automl.classes_.tolist(),
        "preprocessor": prepared.preprocessor,
        "feature_names_in": list(prepared.input_features),
        "feature_names_out": list(prepared.feature_names_out),
        "target_column": target_col,
    }
    save_model(paths["model"], model_bundle)

    # 13. Generate Plots
    saved_plots = []
    if cfg.get("results", {}).get("save_plots", True):
        saved_plots = create_baseline_plots(
            output_dir=paths["plots"],
            classification_metrics=test_metrics,
            y_true=prepared.y_test,
            positive_scores=test_pos_scores,
            telemetry=telemetry.to_dict(),
            positive_label="yes",
            search_history=search_history,
        )

    # 14. Compile and save Metrics JSON
    compiled_metrics = {
        "experiment_id": exp_id,
        "best_estimator": best_estimator_name,
        "best_validation_score": best_val_score,
        "best_hyperparameters": best_config,
        "number_of_trials": trial_count,
        "validation_metrics": val_metrics,
        "test_metrics": test_metrics,
        "calibration": cal_result.to_dict(),
        "quality_under_budget": qub_score,
        "telemetry": telemetry.to_dict(),
        "energy_accounting": energy_accounting,
        "evaluation_evidence": evidence,
    }
    if regret_result is not None:
        compiled_metrics["search_regret"] = regret_result.to_dict()

    write_json(paths["metrics"], compiled_metrics)

    # 15. Compile and save Manifest JSON
    manifest = {
        "experiment_id": exp_id,
        "project": cfg.get("project", {}),
        "configuration": cfg,
        "software": collect_software_metadata(),
        "dataset": {
            **dataset_manifest,
            "train_rows": int(len(prepared.X_train)),
            "validation_rows": int(len(prepared.X_val)),
            "test_rows": int(len(prepared.X_test)),
            "features_out_count": len(prepared.feature_names_out),
        },
        "split_manifest": split_manifest,
        "evidence": evidence,
        "resource_boundary": resource_boundary,
        "artifacts": {k: str(v) for k, v in paths.items()},
        "plots_generated": [str(p) for p in saved_plots],
    }
    write_json(paths["manifest"], manifest)

    # 16. Save Summary Record to experiments_summary.csv and .json
    test_roc_auc_val = test_metrics.get("roc_auc")
    summary_record = {
        "experiment_id": exp_id,
        "dataset": "bank-marketing",
        "task": "binary_classification",
        "seed": random_seed,
        "budget": time_budget,
        "model": best_estimator_name,
        "hyperparameters": json.dumps(best_config),
        "validation_score": round(best_val_score, 5) if best_val_score is not None else None,
        "test_accuracy": round(test_metrics["accuracy"], 5),
        "test_precision": round(test_metrics["precision"], 5) if test_metrics.get("precision") is not None else None,
        "test_recall": round(test_metrics["recall"], 5) if test_metrics.get("recall") is not None else None,
        "test_f1": round(test_metrics["f1"], 5) if test_metrics.get("f1") is not None else None,
        "test_roc_auc": round(test_roc_auc_val, 5) if test_roc_auc_val is not None else None,
        "calibration_error": round(cal_result.expected_calibration_error, 5),
        "runtime": round(telemetry.wall_clock_seconds, 3),
        "cpu_usage": round(telemetry.mean_cpu_percent, 2),
        "memory_usage": round(telemetry.peak_memory_mb, 2),
        "energy": telemetry.energy.energy_joules,
        "energy_proxy_joules": proxy_joules,
        "carbon_proxy_grams": proxy_carbon_grams,
        "energy_proxy_per_candidate_joules": energy_accounting["per_candidate_joules"],
        "number_of_trials": trial_count,
    }
    append_summary_record(results_root, summary_record)

    logger.info(
        "Experiment %s finished: model=%s, val_roc_auc=%.4f, test_roc_auc=%.4f in %.2fs (%d trials)",
        exp_id,
        best_estimator_name,
        best_val_score or 0.0,
        test_roc_auc_val or 0.0,
        telemetry.wall_clock_seconds,
        trial_count,
    )

    return {
        "experiment_id": exp_id,
        "summary": summary_record,
        "metrics": compiled_metrics,
        "paths": paths,
        "manifest": manifest,
    }


def main() -> None:
    """CLI entrypoint for running the baseline experiment."""
    parser = argparse.ArgumentParser(description="Run the O2 reference AutoML baseline.")
    parser.add_argument("--config", default="configs/baseline.yaml", help="Path to config YAML.")
    parser.add_argument("--budget", type=float, default=None, help="Override search budget in seconds.")
    parser.add_argument("--seed", type=int, default=None, help="Override random seed.")
    parser.add_argument("--estimators", nargs="+", default=None, help="Override estimator list.")
    parser.add_argument("--verbose", type=int, default=1, help="FLAML verbosity.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    result = run_baseline_experiment(
        config_input=args.config,
        budget_seconds=args.budget,
        seed=args.seed,
        estimator_list=args.estimators,
        verbose=args.verbose,
    )
    print("\n" + "=" * 60)
    print("O2 BASELINE EXPERIMENT COMPLETED SUCCESSFULLY")
    print("=" * 60)
    for key, value in result["summary"].items():
        print(f"  {key}: {value}")
    print("=" * 60)


if __name__ == "__main__":
    main()
