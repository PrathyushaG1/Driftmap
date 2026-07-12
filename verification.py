"""Golden-path verification used before demos and deployment."""
from src.agents.orchestrator import OrchestratorAgent


result = OrchestratorAgent().process_change("Deprecate Payments API v1")
assert result["status"] == "success", result
context = result["context"]
assert context["total_affected"] == 9
assert len(context["sla_risks"]) == 2
assert context["total_penalty_exposure"] == 15000
assert len(context["compliance_flags"]) == 1
assert result["reports"]["written_report"]
assert result["reports"]["spoken_report"]
assert len(result["agent_trace"]) >= 8
print("DRIFTMAP FINAL VERIFICATION")
print("PASS · 9 affected systems")
print("PASS · 2 SLA risks / $15,000 exposure")
print("PASS · 1 compliance flag")
print(f"PASS · {len(result['agent_trace'])}-step observable agent trace")
print(f"PASS · voice mode: {result['reports']['voice_status']}")
print(f"PASS · {result['cost_summary']['total_duration_seconds']:.3f}s / ${result['cost_summary']['total_cost_usd']:.4f}")
