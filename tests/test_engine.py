import json
from pathlib import Path

from src.agents.discovery import DiscoveryAgent
from src.agents.orchestrator import OrchestratorAgent
from src.utils.context import AgentContext, ChangeTypeClassifier
from src.utils.graph_loader import DependencyGraph


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "data"


def test_dependency_graph_is_internally_consistent_and_demo_sized():
    raw = json.loads((DATA / "dependency-graph.json").read_text(encoding="utf-8"))
    assert len(raw["services"]) == 52
    assert len(raw["dependencies"]) == 134
    assert raw["metadata"]["total_services"] == len(raw["services"])
    assert raw["metadata"]["total_dependencies"] == len(raw["dependencies"])
    service_ids = {service["id"] for service in raw["services"]}
    assert len(service_ids) == len(raw["services"])
    assert all(edge["from"] in service_ids and edge["to"] in service_ids for edge in raw["dependencies"])


def test_graph_resolves_service_names_inside_natural_language():
    graph = DependencyGraph()
    assert graph.find_service_in_text("We are deprecating Payments API v1 next Friday") == "payments-api-v1"
    assert graph.find_service_in_text("Update the tax calculation API version") == "tax-calc-service"


def test_classifier_uses_scenario_intent_not_keyword_order():
    assert ChangeTypeClassifier.classify("Update webhook timeout from 30s to 10s") == "workflow_change"
    assert ChangeTypeClassifier.classify("Migrate user data to EU region") == "data_migration"
    assert ChangeTypeClassifier.classify("Change order fulfillment SLA from 24h to 48h") == "sla_change"


def test_discovery_golden_scenario_maps_curated_blast_radius():
    context = AgentContext(change_description="Deprecate Payments API v1", change_type="api_deprecation")
    result = DiscoveryAgent().analyze(context.change_description, context)
    assert result["status"] == "success"
    assert result["target_service"]["id"] == "payments-api-v1"
    assert result["total_affected"] == 9
    assert {"order-service", "billing-service", "fraud-service"}.issubset(result["critical_path_services"])
    assert all(item["impact_path"][0] == "payments-api-v1" for item in result["affected_systems"])


def test_pipeline_golden_scenario_is_end_to_end_and_observable(tmp_path):
    engine = OrchestratorAgent(log_dir=tmp_path / "logs", audio_dir=tmp_path / "audio")
    result = engine.process_change("Deprecate Payments API v1")

    assert result["status"] == "success"
    context = result["context"]
    assert context["total_affected"] == 9
    assert len(context["sla_risks"]) == 2
    assert context["total_penalty_exposure"] == 15000
    assert len(context["compliance_flags"]) == 1
    assert result["reports"]["written_report"].startswith("# Change Impact Report")
    assert "Impact analysis complete" in result["reports"]["spoken_report"]
    assert len(result["agent_trace"]) >= 8
    assert result["cost_summary"]["on_target"] is True

    run_dir = tmp_path / "logs"
    assert list(run_dir.glob("run_*.jsonl"))
    metadata_files = list(run_dir.glob("run_*_meta.json"))
    assert metadata_files
    metadata = json.loads(metadata_files[0].read_text(encoding="utf-8"))
    assert metadata["status"] == "completed"
    assert metadata["total_steps"] >= 8


def test_unknown_change_returns_actionable_no_match_report(tmp_path):
    engine = OrchestratorAgent(log_dir=tmp_path / "logs", audio_dir=tmp_path / "audio")
    result = engine.process_change("Rotate the undocumented moonbase telemetry key")
    assert result["status"] == "success"
    assert result["context"]["total_affected"] == 0
    assert "No known service" in result["context"]["review_notes"]
    assert result["reports"]["written_report"]
