from pathlib import Path

from src.agents.orchestrator import OrchestratorAgent


APP = Path("src/dashboard/app.py")


def test_dashboard_module_is_syntactically_valid_and_security_gated():
    source = APP.read_text(encoding="utf-8")
    compile(source, str(APP), "exec")
    assert "DRIFTMAP_ACCESS_TOKEN" in source
    assert "manual_validation_required" in source
    assert "voice_consent" in source


def test_dashboard_result_contract_supports_golden_view(tmp_path):
    result = OrchestratorAgent(log_dir=tmp_path / "logs").process_change("Deprecate Payments API v1")
    context = result["context"]
    assert result["status"] == "success"
    assert context["total_affected"] == 9
    assert context["decision_status"] == "blocked"
    assert result["reports"]["written_report"]
    assert result["reports"]["spoken_report"]
    assert result["reports"]["voice_status"] == "text_fallback"
    assert len(result["agent_trace"]) >= 8
