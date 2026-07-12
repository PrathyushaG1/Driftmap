from fastapi.testclient import TestClient

from src.api.app import create_app


def client(tmp_path):
    app = create_app(log_dir=tmp_path / "logs", result_dir=tmp_path / "results")
    return TestClient(app)


def test_health_exposes_live_graph_statistics(tmp_path):
    response = client(tmp_path).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "driftmap-api",
        "graph": {"services": 52, "dependencies": 134},
    }


def test_analyze_persists_result_and_run_history(tmp_path):
    api = client(tmp_path)
    response = api.post("/api/analyze", json={"change_description": "Deprecate Payments API v1"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["context"]["total_affected"] == 9
    assert payload["context"]["total_penalty_exposure"] == 15000
    assert payload["context"]["decision_status"] == "blocked"

    history = api.get("/api/runs")
    assert history.status_code == 200
    assert history.json()["runs"][0]["run_id"] == payload["run_id"]

    detail = api.get(f"/api/runs/{payload['run_id']}")
    assert detail.status_code == 200
    assert detail.json()["run_id"] == payload["run_id"]


def test_analyze_rejects_oversized_descriptions(tmp_path):
    response = client(tmp_path).post("/api/analyze", json={"change_description": "x" * 2001})
    assert response.status_code == 422


def test_unknown_change_remains_fail_closed_over_http(tmp_path):
    response = client(tmp_path).post(
        "/api/analyze",
        json={"change_description": "Rotate undocumented moonbase telemetry key"},
    )
    assert response.status_code == 200
    assert response.json()["context"]["decision_status"] == "manual_validation_required"
