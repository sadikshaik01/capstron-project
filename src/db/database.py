"""SQLite Database Persistence Layer for AutoML Experiments and Audit Records.

Provides persistent storage for:
1. Experiment metadata, parameters, metrics, and manifests.
2. Candidate models, rungs, fidelities, and elimination/promotion traces.
3. Prediction audit logs for real-time and batch customer inferences.
4. Acceptance criteria and negative test verification records.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
import sqlite3
import time
from typing import Any, Mapping, Optional, Sequence

logger = logging.getLogger("db.database")

DEFAULT_DB_PATH = Path("results/experiments.db")


def get_db_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Create or connect to the SQLite database with thread-safe settings."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Initialize database tables with appropriate schemas and indexes."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # 1. Experiments table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS experiments (
        experiment_id TEXT PRIMARY KEY,
        algorithm TEXT NOT NULL,
        dataset TEXT NOT NULL,
        seed INTEGER NOT NULL,
        budget REAL NOT NULL,
        runtime REAL NOT NULL,
        model TEXT,
        hyperparameters TEXT,
        validation_score REAL,
        test_accuracy REAL,
        test_precision REAL,
        test_recall REAL,
        test_f1 REAL,
        test_roc_auc REAL,
        calibration_error REAL,
        cpu_usage REAL,
        memory_usage REAL,
        energy_proxy_joules REAL,
        carbon_proxy_grams REAL,
        number_of_trials INTEGER,
        test_recall_optimal_thresh REAL,
        test_f1_optimal_thresh REAL,
        status TEXT DEFAULT 'COMPLETED',
        manifest_path TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. Candidate evaluations table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        experiment_id TEXT NOT NULL,
        candidate_id TEXT NOT NULL,
        estimator_name TEXT NOT NULL,
        hyperparameters TEXT DEFAULT '{}',
        rung INTEGER DEFAULT 0,
        fidelity REAL DEFAULT 1.0,
        quality_score REAL,
        runtime_seconds REAL,
        cpu_percent REAL,
        memory_mb REAL,
        energy_proxy_joules REAL,
        carbon_proxy_grams REAL,
        status TEXT DEFAULT 'EVALUATED',
        eliminated INTEGER DEFAULT 0,
        promoted INTEGER DEFAULT 0,
        is_selected INTEGER DEFAULT 0,
        rejection_reason TEXT,
        FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id)
    )
    """)

    # Backward-compatible schema migrations for existing SQLite databases
    cursor.execute("PRAGMA table_info(candidates)")
    existing_cols = {row[1] for row in cursor.fetchall()}
    for col_name, col_def in (
        ("hyperparameters", "TEXT DEFAULT '{}'"),
        ("carbon_proxy_grams", "REAL"),
        ("status", "TEXT DEFAULT 'EVALUATED'"),
    ):
        if col_name not in existing_cols:
            cursor.execute(f"ALTER TABLE candidates ADD COLUMN {col_name} {col_def}")

    # 3. Prediction audit logs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS prediction_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        customer_payload TEXT,
        predicted_probability REAL NOT NULL,
        decision_default_th TEXT NOT NULL,
        decision_optimal_th TEXT NOT NULL,
        optimal_threshold REAL NOT NULL,
        latency_ms REAL NOT NULL,
        model_id TEXT
    )
    """)

    # 4. Acceptance criteria and verification tests table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS acceptance_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_id TEXT NOT NULL,
        category TEXT NOT NULL,
        status TEXT NOT NULL,
        measured_value REAL,
        target_value REAL,
        baseline_value REAL,
        details TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_candidates_exp ON candidates(experiment_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_pred_timestamp ON prediction_logs(timestamp)")

    conn.commit()
    conn.close()


def record_experiment(exp_dict: Mapping[str, Any], db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Insert an experiment record without mutating an existing audit row.

    Experiment identifiers are immutable evidence IDs.  Replaying the disk
    synchronisation must not overwrite an older database record or reset its
    timestamp, so a duplicate ID is deliberately ignored.
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    exp_id = exp_dict.get("experiment_id")
    if not exp_id:
        conn.close()
        return

    hp = exp_dict.get("hyperparameters")
    if isinstance(hp, (dict, list)):
        hp_str = json.dumps(hp)
    else:
        hp_str = str(hp) if hp is not None else "{}"

    cursor.execute("""
    INSERT OR IGNORE INTO experiments (
        experiment_id, algorithm, dataset, seed, budget, runtime, model,
        hyperparameters, validation_score, test_accuracy, test_precision,
        test_recall, test_f1, test_roc_auc, calibration_error, cpu_usage,
        memory_usage, energy_proxy_joules, carbon_proxy_grams, number_of_trials,
        test_recall_optimal_thresh, test_f1_optimal_thresh, status, manifest_path
    ) VALUES (
        ?, ?, ?, ?, ?, ?, ?,
        ?, ?, ?, ?,
        ?, ?, ?, ?, ?,
        ?, ?, ?, ?,
        ?, ?, ?, ?
    )
    """, (
        exp_id,
        exp_dict.get("task", exp_dict.get("algorithm", "AutoML")),
        exp_dict.get("dataset", "bank-marketing"),
        int(exp_dict.get("seed", 42)),
        float(exp_dict.get("budget", 60.0)),
        float(exp_dict.get("runtime", 0.0)),
        exp_dict.get("model", "unknown"),
        hp_str,
        float(exp_dict["validation_score"]) if exp_dict.get("validation_score") is not None else None,
        float(exp_dict["test_accuracy"]) if exp_dict.get("test_accuracy") is not None else None,
        float(exp_dict["test_precision"]) if exp_dict.get("test_precision") is not None else None,
        float(exp_dict["test_recall"]) if exp_dict.get("test_recall") is not None else None,
        float(exp_dict["test_f1"]) if exp_dict.get("test_f1") is not None else None,
        float(exp_dict["test_roc_auc"]) if exp_dict.get("test_roc_auc") is not None else None,
        float(exp_dict["calibration_error"]) if exp_dict.get("calibration_error") is not None else None,
        float(exp_dict["cpu_usage"]) if exp_dict.get("cpu_usage") is not None else None,
        float(exp_dict["memory_usage"]) if exp_dict.get("memory_usage") is not None else None,
        float(exp_dict["energy_proxy_joules"]) if exp_dict.get("energy_proxy_joules") is not None else None,
        float(exp_dict["carbon_proxy_grams"]) if exp_dict.get("carbon_proxy_grams") is not None else None,
        int(exp_dict["number_of_trials"]) if exp_dict.get("number_of_trials") is not None else None,
        float(exp_dict["test_recall_optimal_thresh"]) if exp_dict.get("test_recall_optimal_thresh") is not None else None,
        float(exp_dict["test_f1_optimal_thresh"]) if exp_dict.get("test_f1_optimal_thresh") is not None else None,
        exp_dict.get("status", "COMPLETED"),
        exp_dict.get("manifest_path"),
    ))

    conn.commit()
    conn.close()


def record_prediction(
    customer_payload: Mapping[str, Any],
    predicted_probability: float,
    decision_default_th: str,
    decision_optimal_th: str,
    optimal_threshold: float,
    latency_ms: float,
    model_id: Optional[str] = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Log an individual prediction transaction into the audit database."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO prediction_logs (
        customer_payload, predicted_probability, decision_default_th,
        decision_optimal_th, optimal_threshold, latency_ms, model_id
    ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        json.dumps(dict(customer_payload)),
        float(predicted_probability),
        decision_default_th,
        decision_optimal_th,
        float(optimal_threshold),
        float(latency_ms),
        model_id,
    ))
    log_id = cursor.lastrowid or 0
    conn.commit()
    conn.close()
    return log_id


def record_acceptance_test(
    test_id: str,
    category: str,
    status: str,
    measured_value: Optional[float] = None,
    target_value: Optional[float] = None,
    baseline_value: Optional[float] = None,
    details: Optional[str] = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    """Record an acceptance criterion or negative test verification result."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO acceptance_records (
        test_id, category, status, measured_value, target_value, baseline_value, details
    ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        test_id,
        category,
        status,
        measured_value,
        target_value,
        baseline_value,
        details,
    ))
    conn.commit()
    conn.close()


def get_all_experiments(db_path: str | Path = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Retrieve all recorded experiments ordered by timestamp descending."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM experiments ORDER BY created_at DESC")
    rows = cursor.fetchall()
    results = [dict(row) for row in rows]
    conn.close()
    return results


def get_experiment_by_id(exp_id: str, db_path: str | Path = DEFAULT_DB_PATH) -> Optional[dict[str, Any]]:
    """Retrieve an individual experiment record by its unique ID."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM experiments WHERE experiment_id = ?", (exp_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def get_overview_statistics(db_path: str | Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Calculate aggregate KPIs and summary metrics for the overview dashboard."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total_exps FROM experiments")
    total_exps = cursor.fetchone()["total_exps"]

    cursor.execute("SELECT MAX(test_roc_auc) AS best_auc, MAX(test_f1_optimal_thresh) AS best_f1, AVG(runtime) AS avg_time FROM experiments")
    agg = cursor.fetchone()

    cursor.execute("SELECT * FROM experiments ORDER BY test_roc_auc DESC LIMIT 1")
    best_model_row = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) AS total_preds FROM prediction_logs")
    total_preds = cursor.fetchone()["total_preds"]

    conn.close()

    has_experiment_data = bool(total_exps)
    return {
        "total_experiments": total_exps,
        "best_roc_auc": round(float(agg["best_auc"]), 4) if agg and agg["best_auc"] is not None else None,
        "best_f1_score": round(float(agg["best_f1"]), 4) if agg and agg["best_f1"] is not None else None,
        "avg_runtime_seconds": round(float(agg["avg_time"]), 2) if agg and agg["avg_time"] is not None else None,
        "total_predictions_served": total_preds,
        "best_model": dict(best_model_row) if best_model_row else None,
        "system_status": "EVIDENCE_AVAILABLE" if has_experiment_data else "NO_EXPERIMENT_DATA",
        "data_available": has_experiment_data,
        "dataset_name": "UCI Bank Marketing (bank/bank-full.csv)",
        "project_id": "KLCAP-2026-00160",
    }


def record_candidates(
    experiment_id: str,
    candidate_rows: Sequence[Mapping[str, Any]],
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Store candidate-level evidence once without replacing existing rows."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) AS count FROM candidates WHERE experiment_id = ?", (experiment_id,))
    if int(cursor.fetchone()["count"]) > 0:
        conn.close()
        logger.info("Candidate evidence already exists for %s; preserving it unchanged.", experiment_id)
        return 0

    inserted = 0
    for row in candidate_rows:
        hp = row.get("hyperparameters")
        hp_str = json.dumps(hp) if isinstance(hp, (dict, list)) else (str(hp) if hp is not None else "{}")
        status = str(row.get("status", "EVALUATED"))
        cursor.execute(
            """
            INSERT INTO candidates (
                experiment_id, candidate_id, estimator_name, hyperparameters,
                rung, fidelity, quality_score, runtime_seconds, cpu_percent,
                memory_mb, energy_proxy_joules, carbon_proxy_grams, status,
                eliminated, promoted, is_selected, rejection_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                experiment_id,
                str(row.get("candidate_id", "")),
                str(row.get("estimator_name", "unknown")),
                hp_str,
                int(row.get("rung", 0)),
                float(row.get("fidelity", 1.0)),
                float(row["quality_score"]) if row.get("quality_score") is not None else None,
                float(row["runtime_seconds"]) if row.get("runtime_seconds") is not None else None,
                float(row["cpu_percent"]) if row.get("cpu_percent") is not None else None,
                float(row["memory_mb"]) if row.get("memory_mb") is not None else None,
                float(row["energy_proxy_joules"]) if row.get("energy_proxy_joules") is not None else None,
                float(row["carbon_proxy_grams"]) if row.get("carbon_proxy_grams") is not None else None,
                status,
                int(bool(row.get("eliminated", status == "STOPPED_EARLY"))),
                int(bool(row.get("promoted", status in {"PROMOTED", "COMPLETED"}))),
                int(bool(row.get("is_selected", False))),
                row.get("rejection_reason"),
            ),
        )
        inserted += 1

    conn.commit()
    conn.close()
    return inserted


def get_candidates_for_experiment(
    experiment_id: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Retrieve candidate evaluation rows for an experiment ordered by rung and score."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM candidates WHERE experiment_id = ? ORDER BY rung ASC, quality_score DESC",
        (experiment_id,),
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def sync_experiments_from_disk(
    summary_path: str | Path = "results/experiments_summary.json",
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Populate SQLite database from existing JSON summaries and candidate logs on disk."""
    init_db(db_path)
    path = Path(summary_path)
    if not path.exists():
        return 0

    try:
        with open(path, "r", encoding="utf-8") as f:
            records = json.load(f)
    except Exception as exc:
        logger.error("Failed to read %s: %s", path, exc)
        return 0

    results_root = path.parent
    count = 0
    for rec in records:
        record_experiment(rec, db_path=db_path)
        exp_id = rec.get("experiment_id")
        if exp_id:
            metrics_path = results_root / "metrics" / f"{exp_id}.json"
            sh_path = results_root / "logs" / exp_id / "search_history.json"
            if sh_path.exists():
                try:
                    sh_rows = json.loads(sh_path.read_text(encoding="utf-8"))
                    metrics_data = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else {}
                    pareto_all = {
                        c.get("candidate_id"): c
                        for c in metrics_data.get("pareto_summary", {}).get("all_candidates", [])
                        if isinstance(c, dict)
                    }
                    selected_id = metrics_data.get("pareto_summary", {}).get("selected_candidate_id")
                    audit_map = metrics_data.get("pareto_summary", {}).get("feasibility_audit", {})
                    fidelities_seen: list[float] = []
                    cand_rows: list[dict[str, Any]] = []
                    prev_elapsed = 0.0
                    for item in sh_rows:
                        cid = str(item.get("candidate_id", f"trial_{item.get('trial', 0)}"))
                        fid_val = float(item.get("fidelity", {}).get("training_fraction", 1.0)) if isinstance(item.get("fidelity"), dict) else 1.0
                        if fid_val not in fidelities_seen:
                            fidelities_seen.append(fid_val)
                        rung_idx = fidelities_seen.index(fid_val) + 1
                        elapsed_cum = float(item.get("elapsed_seconds", 0.0))
                        trial_dt = max(0.0, elapsed_cum - prev_elapsed)
                        prev_elapsed = elapsed_cum
                        p_info = pareto_all.get(cid, {})
                        est_name = p_info.get("estimator_name") or (cid.split("_")[-1] if "_" in cid else rec.get("model", "unknown"))
                        status = str(item.get("status", "EVALUATED"))
                        rej = (audit_map.get(cid, {}) or {}).get("rejection_reason")
                        if status == "STOPPED_EARLY" and not rej:
                            rej = f"Stopped early at fidelity {fid_val}"
                        cand_rows.append(
                            {
                                "candidate_id": cid,
                                "estimator_name": est_name,
                                "hyperparameters": p_info.get("hyperparameters", {}),
                                "rung": rung_idx,
                                "fidelity": fid_val,
                                "quality_score": item.get("validation_score"),
                                "runtime_seconds": round(trial_dt, 4),
                                "cpu_percent": p_info.get("cost_measurements", {}).get("mean_cpu_percent"),
                                "memory_mb": p_info.get("cost_measurements", {}).get("peak_memory_mb"),
                                "energy_proxy_joules": p_info.get("energy_proxy_joules"),
                                "carbon_proxy_grams": p_info.get("carbon_proxy_grams"),
                                "status": status,
                                "is_selected": (cid == selected_id and abs(fid_val - 1.0) < 1e-6),
                                "rejection_reason": rej,
                            }
                        )
                    if cand_rows:
                        record_candidates(exp_id, cand_rows, db_path=db_path)
                except Exception as exc:
                    logger.debug("Skipping candidate sync for %s: %s", exp_id, exc)
        count += 1

    return count
