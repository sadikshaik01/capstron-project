"""REST API Server for Budget-Aware AutoML Orchestrator.

Provides production HTTP endpoints for:
1. Dataset ingestion, schema validation, and summary preview.
2. Experiment management, background execution, and live telemetry monitoring.
3. Pareto frontier extraction, model ranking, and selection audit trail.
4. Feature explainability, calibration analysis, and condition-wise slices.
5. Real-time single customer inference and batch CSV scoring.
6. Acceptance criteria (AC-1..4) and negative tests (NT-1..6) audit records.
7. Web dashboard static file serving and diagnostic plot asset delivery.
"""

from __future__ import annotations

import csv
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import logging
import math
import mimetypes
from pathlib import Path
import threading
import time
from typing import Any, Mapping, Optional
import urllib.parse

import joblib
import numpy as np
import pandas as pd

from src.data.loader import load_dataset
from src.data.registry import fingerprint_file
from src.data.validator import validate_bank_marketing_dataset
from src.data.splitter import split_dataset
from src.data.preprocessing import fit_transform_splits
from src.db.database import (
    get_all_experiments,
    get_candidates_for_experiment,
    get_experiment_by_id,
    get_overview_statistics,
    init_db,
    record_experiment,
    record_prediction,
    sync_experiments_from_disk,
)
from src.experiments.acceptance import run_full_acceptance_suite
from src.experiments.explainability import compute_local_feature_ablation
from src.metrics.slices import evaluate_condition_slices

logger = logging.getLogger("api.server")

# Kept as a module value so API contract tests can isolate persistence without
# ever mutating the repository's historical experiment database.
API_DB_PATH = Path("results/experiments.db")

ACTIVE_EXPERIMENT: dict[str, Any] = {
    "is_running": False,
    "experiment_id": None,
    "task_type": None,
    "budget": 60.0,
    "elapsed_seconds": 0.0,
    "remaining_budget_seconds": 60.0,
    "status": "IDLE",
    "current_candidate": None,
    "candidates_evaluated": 0,
    "completed_candidates": 0,
    "current_rung": 0,
    "completed_rungs": 0,
    "early_stopped_candidates": 0,
    "current_best_score": None,
    "log_messages": [],
}


def _latest_metrics_file(prefix: str) -> Optional[Path]:
    """Return the newest metrics JSON (excluding *_manifest.json) for a prefix."""
    metrics_dir = Path("results/metrics")
    if not metrics_dir.exists():
        return None
    files = [
        p for p in metrics_dir.glob(f"{prefix}*.json")
        if not p.name.endswith("_manifest.json")
    ]
    if not files:
        return None
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0]


def _load_json_safe(path: Optional[Path]) -> dict[str, Any]:
    if path is None or not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _json_error(message: str, *, status: int = 400, **extra: Any) -> tuple[int, dict[str, str], bytes]:
    """Return a consistent client-safe JSON error response."""
    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization",
    }
    return status, headers, json.dumps({"error": message, **extra}).encode("utf-8")


def _default_dataset_info() -> dict[str, Any]:
    """Derive the dataset response from the validated bundled file.

    The dashboard must not display a fixed row count, split size, or digest
    that can drift away from the actual dataset on disk.
    """
    data_path = Path("bank/bank-full.csv")
    if not data_path.exists():
        return {
            "dataset_name": "UCI Bank Marketing Telemarketing Benchmark",
            "file_path": str(data_path),
            "exists": False,
            "error": "Dataset file not found",
        }
    dataframe = load_dataset(data_path, target_column="y", delimiter=";")
    validation = validate_bank_marketing_dataset(dataframe, target_column="y")
    split = split_dataset(dataframe, target_column="y", random_state=42)
    prepared = fit_transform_splits(split, excluded_features=["duration"])
    class_counts = dataframe["y"].value_counts(dropna=False)
    positive = int(class_counts.get("yes", 0))
    total = int(len(dataframe))
    return {
        "dataset_name": "UCI Bank Marketing Telemarketing Benchmark",
        "file_path": str(data_path),
        "exists": True,
        "target_column": "y",
        "total_instances": total,
        "total_features": int(dataframe.shape[1] - 1),
        "excluded_features": ["duration"],
        "exclusion_rationale": "Prevents target leakage; duration is unknown before call completion.",
        "class_distribution": {
            str(label): int(count) for label, count in class_counts.items()
        } | {"positive_ratio": (positive / total) if total else None},
        "split_partitions": {
            "train": int(len(split.X_train)),
            "val": int(len(split.X_validation)),
            "test": int(len(split.X_test)),
            "ratios": "64/16/20",
            "seed": split.random_state,
        },
        "encoded_dimensions": int(len(prepared.feature_names_out)),
        "provenance_sha256": fingerprint_file(data_path),
        "validation": validation.to_dict(),
    }


def _run_experiment_thread(
    task_type: str,
    budget: float,
    seed: int,
    candidates: int,
    strategy: str = "knee_point",
    cost_metric: str = "carbon_proxy_grams",
) -> None:
    """Execute an experiment in a background worker thread."""
    global ACTIVE_EXPERIMENT
    ACTIVE_EXPERIMENT.update({
        "is_running": True,
        "experiment_id": None,
        "task_type": task_type,
        "budget": budget,
        "elapsed_seconds": 0.0,
        "remaining_budget_seconds": budget,
        "status": "RUNNING",
        "current_candidate": None,
        "candidates_evaluated": 0,
        "completed_candidates": 0,
        "current_rung": 0,
        "completed_rungs": 0,
        "early_stopped_candidates": 0,
        "current_best_score": None,
        "log_messages": [f"Starting {task_type} experiment (budget={budget}s, seed={seed}, strategy={strategy}, cost={cost_metric})..."],
    })

    start_time = time.perf_counter()

    def _on_progress(prog: Mapping[str, Any]) -> None:
        ACTIVE_EXPERIMENT["current_candidate"] = prog.get("current_candidate")
        ACTIVE_EXPERIMENT["candidates_evaluated"] = prog.get("completed_candidates", 0)
        ACTIVE_EXPERIMENT["completed_candidates"] = prog.get("completed_candidates", 0)
        ACTIVE_EXPERIMENT["current_rung"] = prog.get("current_rung", 0)
        ACTIVE_EXPERIMENT["completed_rungs"] = prog.get("completed_rungs", 0)
        ACTIVE_EXPERIMENT["current_best_score"] = prog.get("current_best_score")
        ACTIVE_EXPERIMENT["elapsed_seconds"] = prog.get("elapsed_seconds", round(time.perf_counter() - start_time, 2))
        ACTIVE_EXPERIMENT["remaining_budget_seconds"] = prog.get("remaining_budget_seconds", 0.0)
        ACTIVE_EXPERIMENT["early_stopped_candidates"] = prog.get("early_stopped_candidates", 0)
        cand = prog.get("current_candidate")
        if cand:
            ACTIVE_EXPERIMENT["log_messages"].append(
                f"[Rung {prog.get('current_rung')}] Evaluated {cand} | best_val_auc={prog.get('current_best_score')} | elapsed={prog.get('elapsed_seconds')}s"
            )
            ACTIVE_EXPERIMENT["log_messages"] = ACTIVE_EXPERIMENT["log_messages"][-40:]

    try:
        if task_type == "multifidelity":
            from src.experiments.multifidelity_experiment import run_multifidelity_experiment
            ACTIVE_EXPERIMENT["log_messages"].append("Initializing multi-fidelity Successive Halving controller...")
            res = run_multifidelity_experiment(
                budget_seconds=budget,
                seed=seed,
                n_initial_candidates=candidates,
                selection_strategy=strategy,
                cost_metric=cost_metric,
                progress_callback=_on_progress,
                verbose=0,
            )
            ACTIVE_EXPERIMENT["experiment_id"] = res.get("experiment_id")
            ACTIVE_EXPERIMENT["current_best_score"] = (
                res.get("metrics", {}).get("selected_candidate", {}).get("quality_scores", {}).get("roc_auc")
                or res.get("summary", {}).get("test_roc_auc")
            )
            ACTIVE_EXPERIMENT["status"] = "COMPLETED"
            ACTIVE_EXPERIMENT["log_messages"].append(f"Multi-fidelity run completed successfully. ID: {res.get('experiment_id')}")
        else:
            from src.experiments.baseline import run_baseline_experiment
            ACTIVE_EXPERIMENT["log_messages"].append("Initializing FLAML reference baseline search...")
            res = run_baseline_experiment(
                budget_seconds=budget,
                seed=seed,
                verbose=0,
            )
            ACTIVE_EXPERIMENT["experiment_id"] = res.get("experiment_id")
            ACTIVE_EXPERIMENT["current_best_score"] = res.get("summary", {}).get("test_roc_auc")
            ACTIVE_EXPERIMENT["candidates_evaluated"] = res.get("summary", {}).get("number_of_trials", 0)
            ACTIVE_EXPERIMENT["completed_candidates"] = ACTIVE_EXPERIMENT["candidates_evaluated"]
            ACTIVE_EXPERIMENT["status"] = "COMPLETED"
            ACTIVE_EXPERIMENT["log_messages"].append(f"Baseline run completed successfully. ID: {res.get('experiment_id')}")

        sync_experiments_from_disk(db_path=API_DB_PATH)
    except Exception as exc:
        ACTIVE_EXPERIMENT["status"] = "FAILED"
        ACTIVE_EXPERIMENT["log_messages"].append(f"Execution failed: {str(exc)}")
        logger.error("Background experiment execution error: %s", exc)
    finally:
        elapsed = round(time.perf_counter() - start_time, 2)
        ACTIVE_EXPERIMENT["elapsed_seconds"] = elapsed
        ACTIVE_EXPERIMENT["remaining_budget_seconds"] = round(max(0.0, budget - elapsed), 2)
        ACTIVE_EXPERIMENT["is_running"] = False


def dispatch_api_request(
    method: str,
    raw_path: str,
    body_bytes: bytes = b"",
    headers: Optional[Mapping[str, str]] = None,
) -> tuple[int, dict[str, str], bytes]:
    """In-memory request dispatcher enabling socketless verification and HTTP serving."""
    parsed_url = urllib.parse.urlparse(raw_path)
    path = parsed_url.path
    query = urllib.parse.parse_qs(parsed_url.query)
    method = method.upper()

    response_headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization",
    }

    if method == "OPTIONS":
        return 200, response_headers, b"OK"

    try:
        if method == "GET":
            if path == "/api/health":
                dataset_exists = Path("bank/bank-full.csv").exists()
                try:
                    overview = get_overview_statistics(db_path=API_DB_PATH)
                    database_available = True
                except Exception:  # pragma: no cover - defensive service probe
                    overview = {}
                    database_available = False
                data = {
                    "status": "READY" if dataset_exists and database_available else "DEGRADED",
                    "service": "Budget-Aware AutoML Orchestrator API",
                    "version": "1.0.0",
                    "project_id": "KLCAP-2026-00160",
                    "server_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "dependencies": {
                        "dataset_available": dataset_exists,
                        "database_available": database_available,
                        "experiment_evidence_available": bool(overview.get("data_available")),
                    },
                }
                return 200, response_headers, json.dumps(data).encode("utf-8")

            if path == "/api/overview":
                stats = get_overview_statistics(db_path=API_DB_PATH)
                o3_file = _latest_metrics_file("o3_multifidelity_")
                o2_file = _latest_metrics_file("o2_flaml_")
                o3_m = _load_json_safe(o3_file)
                o2_m = _load_json_safe(o2_file)
                o3_rt = o3_m.get("budget_consumed", {}).get("wall_clock_seconds")
                o2_rt = o2_m.get("telemetry", {}).get("wall_clock_seconds")
                stats["latest_o3_id"] = o3_m.get("experiment_id")
                stats["latest_o2_id"] = o2_m.get("experiment_id")
                stats["latest_o3_runtime"] = o3_rt
                stats["latest_o2_runtime"] = o2_rt
                stats["speedup_factor"] = round(o2_rt / o3_rt, 2) if (o3_rt and o2_rt and o3_rt > 0) else None
                energy = o3_m.get("energy_accounting", {})
                stats["latest_o3_energy_proxy_joules"] = energy.get("total_joules")
                stats["latest_o3_carbon_proxy_grams"] = energy.get("total_carbon_grams")
                stats["energy_is_measured"] = bool(energy.get("is_measured", False))
                stats["evidence_notice"] = "Historical experiment artifacts are exploratory unless explicitly labelled independent acceptance evidence."
                return 200, response_headers, json.dumps(stats).encode("utf-8")

            if path == "/api/dataset/info":
                info = _default_dataset_info()
                return 200, response_headers, json.dumps(info).encode("utf-8")

            if path == "/api/dataset/preview":
                raw_limit = query.get("limit", ["15"])[0]
                try:
                    limit = int(raw_limit)
                except (TypeError, ValueError):
                    return 400, response_headers, json.dumps({"error": "limit must be an integer between 1 and 100."}).encode("utf-8")
                if not 1 <= limit <= 100:
                    return 400, response_headers, json.dumps({"error": "limit must be between 1 and 100."}).encode("utf-8")
                data_path = Path("bank/bank-full.csv")
                if not data_path.exists():
                    return 404, response_headers, json.dumps({"error": "Dataset file not found"}).encode("utf-8")
                df = pd.read_csv(data_path, sep=";", nrows=limit)
                out = {"columns": list(df.columns), "rows": df.to_dict(orient="records"), "limit": limit}
                return 200, response_headers, json.dumps(out).encode("utf-8")

            if path == "/api/experiments":
                experiments = get_all_experiments(db_path=API_DB_PATH)
                out = {"count": len(experiments), "experiments": experiments}
                return 200, response_headers, json.dumps(out).encode("utf-8")

            if path.startswith("/api/experiments/active"):
                return 200, response_headers, json.dumps(ACTIVE_EXPERIMENT).encode("utf-8")

            if path.startswith("/api/experiments/"):
                exp_id = path.replace("/api/experiments/", "").strip()
                exp = get_experiment_by_id(exp_id, db_path=API_DB_PATH)
                if not exp:
                    return 404, response_headers, json.dumps({"error": f"Experiment {exp_id} not found"}).encode("utf-8")
                metrics_file = Path(f"results/metrics/{exp_id}.json")
                full_metrics = None
                if metrics_file.exists():
                    try:
                        with open(metrics_file, "r", encoding="utf-8") as f:
                            full_metrics = json.load(f)
                    except Exception:
                        pass
                return 200, response_headers, json.dumps({"summary": exp, "details": full_metrics}).encode("utf-8")

            if path == "/api/models/comparison":
                summary_file = Path("results/experiments_summary.json")
                models = []
                if summary_file.exists():
                    try:
                        with open(summary_file, "r", encoding="utf-8") as f:
                            models = json.load(f)
                    except Exception:
                        pass
                return 200, response_headers, json.dumps({"count": len(models), "comparison_table": models}).encode("utf-8")

            if path == "/api/pareto":
                latest_o3 = _latest_metrics_file("o3_multifidelity_")
                content = _load_json_safe(latest_o3)
                pareto_summary = content.get("pareto_summary", {})
                all_cands = pareto_summary.get("all_candidates", [])
                frontier_ids = set(pareto_summary.get("frontier_candidates", []))
                frontier_cands = [c for c in all_cands if c.get("candidate_id") in frontier_ids]
                selected_id = pareto_summary.get("selected_candidate_id")
                rationale = pareto_summary.get("selection_rationale") or content.get("explainability", {}).get("selection_rationale")
                pareto_data = {
                    "experiment_id": content.get("experiment_id") or (latest_o3.stem if latest_o3 else None),
                    "selection_strategy": content.get("selection_strategy", "knee_point"),
                    "cost_metric": pareto_summary.get("cost_metric") or content.get("active_cost_metric", "wall_clock_seconds"),
                    "carbon_normalised_status": content.get("carbon_normalised_status", "not_recorded"),
                    "selection_rationale": rationale or "No O3 Pareto evaluation available.",
                    "selected_candidate_id": selected_id,
                    "pareto_frontier": frontier_cands,
                    "all_candidates": all_cands,
                    "feasibility_audit": pareto_summary.get("feasibility_audit", {}),
                }
                return 200, response_headers, json.dumps(pareto_data).encode("utf-8")

            if path == "/api/explainability":
                latest_o3 = _latest_metrics_file("o3_multifidelity_")
                content = _load_json_safe(latest_o3)
                exp_block = content.get("explainability", {})
                feat_imp = exp_block.get("feature_importance", {})
                thresh = exp_block.get("decision_threshold_analysis", {})
                data = {
                    "experiment_id": content.get("experiment_id"),
                    "available": bool(exp_block),
                    "global_permutation_importance": feat_imp.get("top_features", []),
                    "decision_threshold_analysis": thresh,
                    "condition_slices": content.get("condition_slices", {}),
                    "local_prediction_explanation": exp_block.get("local_prediction_explanation", {}),
                    "selection_rationale": exp_block.get("selection_rationale"),
                }
                return 200, response_headers, json.dumps(data).encode("utf-8")

            if path == "/api/telemetry":
                latest_o3 = _latest_metrics_file("o3_multifidelity_")
                latest_o2 = _latest_metrics_file("o2_flaml_")
                o3_m = _load_json_safe(latest_o3)
                o2_m = _load_json_safe(latest_o2)
                o3_manifest = _load_json_safe(
                    Path(f"results/metrics/{latest_o3.stem}_manifest.json") if latest_o3 else None
                )
                ec = o3_m.get("energy_accounting", {})
                if not isinstance(ec, dict):
                    ec = {}
                if not ec:
                    ec = o3_manifest.get("energy_carbon", {})
                assumptions = ec.get("assumptions", {})
                o2_energy = o2_m.get("energy_accounting", {})
                if not isinstance(o2_energy, dict):
                    o2_energy = {}
                data = {
                    "o3_experiment_id": o3_m.get("experiment_id"),
                    "o2_experiment_id": o2_m.get("experiment_id"),
                    "host_environment": o3_manifest.get("software", {}).get("platform", "Windows"),
                    "is_measured": bool(ec.get("is_measured", False)),
                    "method": ec.get("method", "unavailable"),
                    "status": ec.get("status", "unavailable"),
                    "carbon_status": ec.get("carbon_status", "unavailable"),
                    "idle_power_watts": assumptions.get("idle_power_watts", 15.0),
                    "max_tdp_watts": assumptions.get("max_tdp_watts", 65.0),
                    "logical_cpu_count": assumptions.get("logical_cpu_count"),
                    "grid_carbon_intensity_g_per_kwh": assumptions.get("grid_carbon_intensity_g_per_kwh"),
                    "carbon_intensity_source": assumptions.get("carbon_intensity_source"),
                    "o3_energy_proxy_joules": ec.get("total_joules"),
                    "o3_energy_per_candidate_joules": ec.get("per_candidate_joules"),
                    "o3_carbon_proxy_grams": ec.get("total_carbon_grams"),
                    "o3_runtime_seconds": o3_m.get("budget_consumed", {}).get("wall_clock_seconds"),
                    "o2_runtime_seconds": o2_m.get("telemetry", {}).get("wall_clock_seconds"),
                    "o2_energy_status": o2_energy.get("status", o2_m.get("telemetry", {}).get("energy", {}).get("status", "unavailable")),
                    "o2_energy_joules": o2_energy.get("total_joules", o2_m.get("telemetry", {}).get("energy", {}).get("energy_joules")),
                    "o2_energy_per_candidate_joules": o2_energy.get("per_candidate_joules"),
                    "limitations": ec.get("limitations", ["No comparable O2/O3 energy accounting is available for legacy artifacts."]),
                }
                return 200, response_headers, json.dumps(data).encode("utf-8")

            if path == "/api/multifidelity":
                latest_o3 = _latest_metrics_file("o3_multifidelity_")
                o3_m = _load_json_safe(latest_o3)
                exp_id = o3_m.get("experiment_id") or (latest_o3.stem if latest_o3 else None)
                sh_path = Path(f"results/logs/{exp_id}/search_history.json") if exp_id else None
                sh_rows: list[dict[str, Any]] = []
                if sh_path and sh_path.exists():
                    try:
                        sh_rows = json.loads(sh_path.read_text(encoding="utf-8"))
                    except Exception:
                        sh_rows = []
                rungs_map: dict[float, dict[str, Any]] = {}
                for row in sh_rows:
                    fid = float(row.get("fidelity", {}).get("training_fraction", 1.0)) if isinstance(row.get("fidelity"), dict) else 1.0
                    entry = rungs_map.setdefault(fid, {"fidelity": fid, "evaluated": 0, "promoted": 0, "stopped_early": 0, "completed": 0, "best_val_score": None})
                    entry["evaluated"] += 1
                    st = row.get("status", "")
                    if st == "PROMOTED":
                        entry["promoted"] += 1
                    elif st == "STOPPED_EARLY":
                        entry["stopped_early"] += 1
                    elif st == "COMPLETED":
                        entry["completed"] += 1
                    sc = row.get("validation_score")
                    if sc is not None and (entry["best_val_score"] is None or sc > entry["best_val_score"]):
                        entry["best_val_score"] = round(float(sc), 5)
                rungs = [rungs_map[k] for k in sorted(rungs_map.keys())]
                db_cands = get_candidates_for_experiment(exp_id, db_path=API_DB_PATH) if exp_id else []
                return 200, response_headers, json.dumps({
                    "experiment_id": exp_id,
                    "budget_consumed": o3_m.get("budget_consumed", {}),
                    "rungs": rungs,
                    "total_evaluations": len(sh_rows),
                    "candidates": db_cands,
                }).encode("utf-8")

            if path == "/api/results/latest":
                latest_o3 = _latest_metrics_file("o3_multifidelity_")
                latest_o2 = _latest_metrics_file("o2_flaml_")
                o3_m = _load_json_safe(latest_o3)
                o2_m = _load_json_safe(latest_o2)
                o3_manifest = _load_json_safe(Path(f"results/metrics/{latest_o3.stem}_manifest.json") if latest_o3 else None)
                acc_report = _load_json_safe(Path("results/acceptance/acceptance_report_current.json"))
                return 200, response_headers, json.dumps({
                    "o3_metrics": o3_m,
                    "o3_manifest": o3_manifest,
                    "o2_metrics": o2_m,
                    "acceptance": acc_report,
                }).encode("utf-8")

            if path == "/api/charts/diagnostics":
                from sklearn.metrics import f1_score, precision_score, recall_score, roc_curve

                latest_o3 = _latest_metrics_file("o3_multifidelity_")
                latest_o2 = _latest_metrics_file("o2_flaml_")
                o3_m = _load_json_safe(latest_o3)
                o2_m = _load_json_safe(latest_o2)
                exp_id = o3_m.get("experiment_id") or (latest_o3.stem if latest_o3 else None)
                pred_path = Path(f"results/predictions/{exp_id}_test_predictions.csv") if exp_id else None

                roc_points: list[dict[str, float]] = []
                threshold_sweep: list[dict[str, float]] = []
                if pred_path and pred_path.exists():
                    try:
                        pred_df = pd.read_csv(pred_path)
                        y_true_bin = (pred_df["true_label"].astype(str) == "yes").astype(int).to_numpy()
                        y_prob = pred_df["probability_yes"].astype(float).to_numpy()
                        fpr, tpr, _ = roc_curve(y_true_bin, y_prob)
                        step = max(1, len(fpr) // 45)
                        idxs = list(range(0, len(fpr), step))
                        if idxs[-1] != len(fpr) - 1:
                            idxs.append(len(fpr) - 1)
                        roc_points = [{"fpr": round(float(fpr[i]), 4), "tpr": round(float(tpr[i]), 4)} for i in idxs]
                        for th in np.linspace(0.05, 0.90, 18):
                            preds_th = (y_prob >= th).astype(int)
                            threshold_sweep.append({
                                "threshold": round(float(th), 3),
                                "precision": round(float(precision_score(y_true_bin, preds_th, zero_division=0)), 4),
                                "recall": round(float(recall_score(y_true_bin, preds_th, zero_division=0)), 4),
                                "f1": round(float(f1_score(y_true_bin, preds_th, zero_division=0)), 4),
                            })
                    except Exception as exc:
                        logger.warning("Failed computing diagnostics from %s: %s", pred_path, exc)

                return 200, response_headers, json.dumps({
                    "experiment_id": exp_id,
                    "roc_curve": roc_points,
                    "roc_auc": o3_m.get("test_metrics_default_threshold", {}).get("roc_auc"),
                    "threshold_sweep": threshold_sweep,
                    "optimal_threshold": o3_m.get("explainability", {}).get("decision_threshold_analysis", {}).get("optimal_threshold"),
                    "confusion_matrix_default": o3_m.get("test_metrics_default_threshold", {}).get("confusion_matrix"),
                    "confusion_matrix_optimal": o3_m.get("test_metrics_optimal_threshold", {}).get("confusion_matrix"),
                    "calibration": o3_m.get("calibration", {}),
                    "candidates": o3_m.get("pareto_summary", {}).get("all_candidates", []),
                    "selected_candidate_id": o3_m.get("pareto_summary", {}).get("selected_candidate_id"),
                    "o2_reference": {
                        "experiment_id": o2_m.get("experiment_id"),
                        "runtime_seconds": o2_m.get("telemetry", {}).get("wall_clock_seconds"),
                        "test_roc_auc": o2_m.get("test_metrics", {}).get("roc_auc"),
                    },
                }).encode("utf-8")

            if path == "/api/acceptance":
                report_path = Path("results/acceptance/acceptance_report_current.json")
                report = _load_json_safe(report_path)
                if not report:
                    report = {
                        "overall_status": "NOT_RUN",
                        "all_passed": False,
                        "message": "No current acceptance report exists. Run scripts/run_acceptance.py explicitly; GET requests never generate or overwrite evidence.",
                    }
                return 200, response_headers, json.dumps(report).encode("utf-8")

            if path == "/api/reports/export":
                fmt = query.get("format", ["json"])[0].lower()
                experiments = get_all_experiments(db_path=API_DB_PATH)
                if fmt == "csv":
                    output = io.StringIO()
                    if experiments:
                        writer = csv.DictWriter(output, fieldnames=list(experiments[0].keys()))
                        writer.writeheader()
                        writer.writerows(experiments)
                    content = output.getvalue().encode("utf-8")
                    response_headers["Content-Type"] = "text/csv"
                    response_headers["Content-Disposition"] = "attachment; filename=experiments_export.csv"
                    return 200, response_headers, content
                return 200, response_headers, json.dumps({"experiments": experiments}).encode("utf-8")

            # Static web files
            if path in ("/", "/index.html"):
                p = Path("src/web/index.html")
                if p.exists():
                    response_headers["Content-Type"] = "text/html; charset=utf-8"
                    return 200, response_headers, p.read_bytes()

            return 404, response_headers, json.dumps({"error": f"Path {path} not found"}).encode("utf-8")

        elif method == "POST":
            try:
                payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else {}
            except (UnicodeDecodeError, json.JSONDecodeError):
                return 400, response_headers, json.dumps({"error": "Request body must be valid UTF-8 JSON."}).encode("utf-8")
            if not isinstance(payload, dict):
                return 400, response_headers, json.dumps({"error": "JSON request body must be an object."}).encode("utf-8")

            if path == "/api/dataset/validate":
                info = _default_dataset_info()
                if not info.get("exists"):
                    return 404, response_headers, json.dumps(info).encode("utf-8")
                validation = info.get("validation", {})
                return 200, response_headers, json.dumps({
                    "status": "VALID" if not validation.get("errors") else "INVALID",
                    "dataset": info,
                }).encode("utf-8")

            if path == "/api/predict":
                from scripts.predict_customer import validate_customer

                start_time = time.perf_counter()
                validation_errors = validate_customer(payload)
                if validation_errors:
                    return 400, response_headers, json.dumps({
                        "error": "Customer input validation failed.",
                        "validation_errors": validation_errors,
                    }).encode("utf-8")

                model_files = sorted(
                    Path("results/models").glob("o3_multifidelity_*.joblib"),
                    key=lambda p: p.stat().st_mtime,
                    reverse=True,
                )
                if not model_files:
                    model_files = sorted(
                        Path("results/models").glob("*.joblib"),
                        key=lambda p: p.stat().st_mtime,
                        reverse=True,
                    )
                if not model_files:
                    return 404, response_headers, json.dumps({"error": "No trained model found"}).encode("utf-8")

                bundle_path = model_files[0]
                bundle = joblib.load(bundle_path)
                estimator = bundle.get("model") or bundle.get("estimator") or bundle.get("automl_estimator")
                preprocessor = bundle.get("preprocessor")
                if estimator is None or preprocessor is None:
                    return 500, response_headers, json.dumps({"error": f"Model bundle {bundle_path.name} is incomplete"}).encode("utf-8")

                optimal_th = float(
                    bundle.get("optimal_decision_threshold")
                    or bundle.get("optimal_threshold")
                    or bundle.get("threshold")
                    or 0.50
                )

                df_row = pd.DataFrame([payload])
                X_trans = preprocessor.transform(df_row)
                classes = list(bundle.get("classes") or getattr(estimator, "classes_", ["no", "yes"]))
                pos_idx = classes.index("yes") if "yes" in classes else min(1, len(classes) - 1)
                proba = float(estimator.predict_proba(X_trans)[0, pos_idx])

                decision_default = "yes" if proba >= 0.50 else "no"
                decision_optimal = "yes" if proba >= optimal_th else "no"
                latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

                feature_names = bundle.get("feature_names_out") or preprocessor.get_feature_names_out()
                explanation = compute_local_feature_ablation(
                    estimator, X_trans, feature_names, row_index=0, positive_label="yes", top_n=5
                )

                record_prediction(
                    customer_payload=payload,
                    predicted_probability=proba,
                    decision_default_th=decision_default,
                    decision_optimal_th=decision_optimal,
                    optimal_threshold=optimal_th,
                    latency_ms=latency_ms,
                    model_id=bundle_path.stem,
                    db_path=API_DB_PATH,
                )

                res = {
                    "predicted_probability": round(proba, 4),
                    "predicted_percentage": f"{round(proba * 100.0, 1)}%",
                    "decision_default_threshold_0_50": decision_default,
                    "decision_optimal_threshold": decision_optimal,
                    "optimal_threshold": round(optimal_th, 4),
                    "inference_latency_ms": latency_ms,
                    "model_used": bundle_path.name,
                    "local_explanation": explanation.get("top_feature_sensitivities", []),
                }
                return 200, response_headers, json.dumps(res).encode("utf-8")

            if path == "/api/experiments/run":
                if ACTIVE_EXPERIMENT.get("is_running"):
                    return 409, response_headers, json.dumps({"error": "An experiment is already running."}).encode("utf-8")

                task_type = str(payload.get("task_type", "multifidelity")).lower()
                try:
                    budget = float(payload.get("budget", 60.0))
                    seed = int(payload.get("seed", 42))
                    candidates = int(payload.get("candidates", 12))
                except (TypeError, ValueError):
                    return 400, response_headers, json.dumps({"error": "budget, seed, and candidates must be numeric."}).encode("utf-8")
                strategy = str(payload.get("strategy", "knee_point"))
                cost_metric = str(payload.get("cost_metric", "carbon_proxy_grams"))

                if task_type not in {"multifidelity", "baseline"}:
                    return 400, response_headers, json.dumps({"error": "task_type must be 'multifidelity' or 'baseline'."}).encode("utf-8")
                if not math.isfinite(budget) or budget <= 0 or candidates < 1:
                    return 400, response_headers, json.dumps({"error": "budget must be > 0 and candidates >= 1"}).encode("utf-8")
                if strategy not in {"knee_point", "best_quality", "lowest_cost"}:
                    return 400, response_headers, json.dumps({"error": "strategy must be knee_point, best_quality, or lowest_cost."}).encode("utf-8")
                if cost_metric not in {"wall_clock_seconds", "energy_proxy_joules", "carbon_proxy_grams"}:
                    return 400, response_headers, json.dumps({"error": "Unsupported cost_metric."}).encode("utf-8")

                thread = threading.Thread(
                    target=_run_experiment_thread,
                    args=(task_type, budget, seed, candidates, strategy, cost_metric),
                    daemon=True,
                )
                thread.start()

                res = {
                    "status": "QUEUED",
                    "message": f"Launched {task_type} experiment (budget={budget}s, strategy={strategy}, cost={cost_metric}).",
                    "task_type": task_type,
                    "budget": budget,
                    "seed": seed,
                    "strategy": strategy,
                    "cost_metric": cost_metric,
                }
                return 202, response_headers, json.dumps(res).encode("utf-8")

            return 404, response_headers, json.dumps({"error": f"POST {path} not found"}).encode("utf-8")

        return 405, response_headers, json.dumps({"error": "Method Not Allowed"}).encode("utf-8")

    except Exception as exc:
        logger.exception("Error processing %s %s: %s", method, path, exc)
        return 500, response_headers, json.dumps({"error": "Internal server error."}).encode("utf-8")


class AutoMLApiHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler providing REST endpoints and serving web dashboard assets."""

    server_version = "AutoML-Orchestrator/1.0"

    def do_OPTIONS(self) -> None:
        status, headers, body = dispatch_api_request("OPTIONS", self.path)
        self._write_response(status, headers, body)

    def do_GET(self) -> None:
        status, headers, body = dispatch_api_request("GET", self.path)
        self._write_response(status, headers, body)

    def do_POST(self) -> None:
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length)
        status, headers, body = dispatch_api_request("POST", self.path, post_data)
        self._write_response(status, headers, body)

    def _write_response(self, status: int, headers: Mapping[str, str], body: bytes) -> None:
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Launch the multi-threaded HTTP server."""
    init_db(API_DB_PATH)
    sync_experiments_from_disk(db_path=API_DB_PATH)

    server_address = (host, port)
    httpd = ThreadingHTTPServer(server_address, AutoMLApiHandler)
    logger.info("AutoML REST API & Web Dashboard running on http://%s:%d", host, port)
    print(f"=================================================================")
    print(f" AutoML Orchestrator REST API & Web Dashboard Running")
    print(f" URL: http://{host}:{port}/")
    print(f" API Health: http://{host}:{port}/api/health")
    print(f" Overview: http://{host}:{port}/api/overview")
    print(f" Press Ctrl+C to terminate the server.")
    print(f"=================================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_server()
