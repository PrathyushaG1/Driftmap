from src.agents.orchestrator import OrchestratorAgent
from src.agents.reporter import ReporterAgent
from src.agents.sla_guardian import SLAGuardianAgent
from src.utils.context import AgentContext
from src.utils.logger import AgentLogger
from src.utils.security import access_allowed


def test_generic_change_maps_callers_as_impacted_dependents(tmp_path):
    result = OrchestratorAgent(log_dir=tmp_path / "logs").process_change(
        "Change Tax Calculation Service timeout to 250ms"
    )
    affected = {item["service_id"] for item in result["context"]["affected_systems"]}
    assert {"order-service", "billing-service"}.issubset(affected)


def test_unknown_change_requires_manual_validation_instead_of_standard_approval(tmp_path):
    result = OrchestratorAgent(log_dir=tmp_path / "logs").process_change(
        "Rotate the undocumented moonbase telemetry key"
    )
    assert result["status"] == "success"
    assert result["context"]["decision_status"] == "manual_validation_required"
    assert result["metadata"]["quality_gate"] == "needs_review"


def test_approval_routing_uses_registry_brackets():
    guardian = SLAGuardianAgent()
    assert guardian.approval_route(4_000) == ("low", ["Team Lead"])
    assert guardian.approval_route(15_000) == ("medium", ["Engineering Manager"])
    assert guardian.approval_route(50_000) == ("high", ["VP Engineering"])
    assert guardian.approval_route(50_001) == ("critical", ["CTO"])


def test_reporter_never_calls_external_tts_without_per_run_consent(monkeypatch):
    reporter = ReporterAgent(elevenlabs_api_key="configured-test-key")
    calls = []
    monkeypatch.setattr(reporter.tts, "speak", lambda text: calls.append(text) or "report.mp3")
    context = AgentContext(change_description="Change user-service", change_type="workflow_change")

    without_consent = reporter.synthesize(context, allow_external_tts=False)
    with_consent = reporter.synthesize(context, allow_external_tts=True)

    assert without_consent["audio_path"] is None
    assert without_consent["voice_status"] == "consent_required"
    assert with_consent["audio_path"] == "report.mp3"
    assert len(calls) == 1


def test_pci_control_severity_cannot_be_weaker_than_framework_definition(tmp_path):
    result = OrchestratorAgent(log_dir=tmp_path / "logs").process_change("Deprecate Payments API v1")
    flag = result["context"]["compliance_flags"][0]
    assert flag["requirement_id"] == "PCI-2"
    assert flag["risk_level"] == "violation"
    assert flag["is_blocking"] is True


def test_deployment_access_token_is_checked_with_fail_closed_semantics():
    assert access_allowed(configured_token=None, supplied_token=None) is True
    assert access_allowed(configured_token="correct-horse", supplied_token="correct-horse") is True
    assert access_allowed(configured_token="correct-horse", supplied_token="wrong") is False
    assert access_allowed(configured_token="correct-horse", supplied_token=None) is False


def test_logger_redacts_secret_like_values_before_persisting():
    compact = AgentLogger._compact({"change": "rotate api_key=super-secret-value token: bearer-token"})
    encoded = str(compact)
    assert "super-secret-value" not in encoded
    assert "bearer-token" not in encoded
    assert "[REDACTED]" in encoded
