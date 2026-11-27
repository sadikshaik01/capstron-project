"""Tests for the REST API server request dispatcher."""

import json
import pytest

import src.api.server as server
from src.db.database import init_db, sync_experiments_from_disk


@pytest.fixture(autouse=True)
def setup_test_db(tmp_path, monkeypatch):
    """Use an isolated SQLite file; never synchronise into historical evidence."""
    test_db = tmp_path / "api_test.db"
    monkeypatch.setattr(server, "API_DB_PATH", test_db)
    init_db(test_db)
    sync_experiments_from_disk(db_path=test_db)


def dispatch_api_request(*args, **kwargs):
    return server.dispatch_api_request(*args, **kwargs)


def test_api_health():
    status, headers, body = dispatch_api_request("GET", "/api/health")
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert data["status"] in {"READY", "DEGRADED"}
    assert data["project_id"] == "KLCAP-2026-00160"
    assert "dependencies" in data


def test_api_overview():
    status, headers, body = dispatch_api_request("GET", "/api/overview")
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert "total_experiments" in data
    assert "best_roc_auc" in data


def test_api_dataset_info():
    status, headers, body = dispatch_api_request("GET", "/api/dataset/info")
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert data["total_instances"] == 45211
    assert "duration" in data["excluded_features"]
    assert len(data["provenance_sha256"]) == 64


def test_api_dataset_preview():
    status, headers, body = dispatch_api_request("GET", "/api/dataset/preview?limit=5")
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert len(data["rows"]) == 5


def test_api_dataset_preview_rejects_invalid_limit():
    for endpoint in ("/api/dataset/preview?limit=abc", "/api/dataset/preview?limit=-1", "/api/dataset/preview?limit=101"):
        status, _, body = dispatch_api_request("GET", endpoint)
        assert status == 400
        assert "error" in json.loads(body.decode("utf-8"))


def test_api_models_comparison():
    status, headers, body = dispatch_api_request("GET", "/api/models/comparison")
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert "comparison_table" in data


def test_api_telemetry():
    status, headers, body = dispatch_api_request("GET", "/api/telemetry")
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert "max_tdp_watts" in data
    assert data["is_measured"] is False


def test_api_pareto_and_explainability_and_multifidelity():
    for ep in ("/api/pareto", "/api/explainability", "/api/multifidelity", "/api/results/latest", "/api/charts/diagnostics"):
        status, _, body = dispatch_api_request("GET", ep)
        assert status == 200
        data = json.loads(body.decode("utf-8"))
        assert isinstance(data, dict)

    diag = json.loads(dispatch_api_request("GET", "/api/charts/diagnostics")[2].decode("utf-8"))
    assert len(diag.get("roc_curve", [])) > 5
    assert len(diag.get("threshold_sweep", [])) > 5

    pareto = json.loads(dispatch_api_request("GET", "/api/pareto")[2].decode("utf-8"))
    assert "pareto_frontier" in pareto
    assert "all_candidates" in pareto


def test_api_predict_rejects_invalid_customer():
    bad_payload = {"age": 10, "job": "invalid_job"}
    status, _, body = dispatch_api_request("POST", "/api/predict", json.dumps(bad_payload).encode("utf-8"))
    assert status == 400
    data = json.loads(body.decode("utf-8"))
    assert "validation_errors" in data
    assert len(data["validation_errors"]) > 0


def test_api_predict_rejects_non_finite_customer_values():
    payload = {
        "age": "NaN", "job": "management", "marital": "married", "education": "tertiary",
        "default": "no", "balance": 3000, "housing": "yes", "loan": "no", "contact": "cellular",
        "day": 10, "month": "jun", "campaign": 2, "pdays": -1, "previous": 0, "poutcome": "unknown",
    }
    status, _, body = dispatch_api_request("POST", "/api/predict", json.dumps(payload).encode("utf-8"))
    assert status == 400
    assert "finite" in " ".join(json.loads(body.decode("utf-8"))["validation_errors"])


def test_api_predict_single():
    customer = {
        "age": 42,
        "job": "management",
        "marital": "married",
        "education": "tertiary",
        "default": "no",
        "balance": 3000,
        "housing": "yes",
        "loan": "no",
        "contact": "cellular",
        "day": 10,
        "month": "jun",
        "campaign": 2,
        "pdays": -1,
        "previous": 0,
        "poutcome": "unknown",
    }
    body_bytes = json.dumps(customer).encode("utf-8")
    status, headers, body = dispatch_api_request("POST", "/api/predict", body_bytes)
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert "predicted_probability" in data
    assert "decision_default_threshold_0_50" in data
    assert "decision_optimal_threshold" in data


def test_api_acceptance():
    status, headers, body = dispatch_api_request("GET", "/api/acceptance")
    assert status == 200
    data = json.loads(body.decode("utf-8"))
    assert data["all_passed"] is False
    assert data["overall_status"] in {"NOT_RUN", "NON_PASS"}
    if data["overall_status"] == "NON_PASS":
        assert "kpi_summary" in data


def test_api_rejects_malformed_json_and_unknown_task_type():
    status, _, body = dispatch_api_request("POST", "/api/experiments/run", b"not-json")
    assert status == 400
    assert "valid UTF-8 JSON" in json.loads(body.decode("utf-8"))["error"]

    status, _, body = dispatch_api_request(
        "POST", "/api/experiments/run", json.dumps({"task_type": "surprise"}).encode("utf-8")
    )
    assert status == 400
    assert "task_type" in json.loads(body.decode("utf-8"))["error"]


def test_api_dataset_validation_endpoint():
    status, _, body = dispatch_api_request("POST", "/api/dataset/validate", b"{}")
    assert status == 200
    assert json.loads(body.decode("utf-8"))["status"] == "VALID"


def test_serve_dashboard_index():
    status, headers, body = dispatch_api_request("GET", "/")
    assert status == 200
    html = body.decode("utf-8")
    assert "Budget-Aware AutoML Orchestrator" in html
