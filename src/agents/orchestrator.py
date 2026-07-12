"""Manager agent coordinating planning, parallel specialists, review, and delivery."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import time
from typing import Any

from src.agents.compliance import ComplianceAgent
from src.agents.discovery import DiscoveryAgent
from src.agents.reporter import ReporterAgent
from src.agents.sla_guardian import SLAGuardianAgent
from src.utils.context import AgentContext, ChangeTypeClassifier
from src.utils.cost_tracker import CostTracker
from src.utils.logger import AgentLogger


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class OrchestratorAgent:
    def __init__(self, elevenlabs_api_key: str | None = None, log_dir: str | Path | None = None, audio_dir: str | Path | None = None):
        self.discovery = DiscoveryAgent()
        self.sla_guardian = SLAGuardianAgent()
        self.compliance = ComplianceAgent()
        self.reporter = ReporterAgent(elevenlabs_api_key, audio_dir)
        self.log_dir = log_dir

    def process_change(
        self,
        change_description: str,
        session_history: list[dict[str, Any]] | None = None,
        *,
        allow_external_tts: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if not change_description.strip():
            return {"status": "error", "error": "Change description is required", "change_description": change_description}
        if len(change_description) > 2_000:
            return {"status": "error", "error": "Change description exceeds 2,000 characters", "change_description": change_description[:100]}
        logger = AgentLogger(self.log_dir)
        costs = CostTracker()
        context = AgentContext(
            change_description=change_description.strip(),
            change_type=ChangeTypeClassifier.classify(change_description),
            run_id=logger.run_id,
            started_at=_now(),
            session_history=(session_history or [])[-5:],
        )
        plan = ChangeTypeClassifier.get_delegation_plan(context.change_type)
        logger.log("orchestrator", "plan", input_data={"change": context.change_description}, output_data=plan)

        try:
            logger.handoff("orchestrator", "discovery", {"change_type": context.change_type})
            discovery = self.discovery.analyze(context.change_description, context)
            context.affected_systems = discovery["affected_systems"]
            context.total_affected = discovery["total_affected"]
            context.critical_path_services = discovery["critical_path_services"]
            step = costs.record("discovery", "map_dependencies", 420, 680)
            logger.log("discovery", "map_dependencies", duration_ms=discovery["duration_ms"], tokens=1100, cost=step["cost_usd"], output_data={"affected": context.total_affected, "critical": context.critical_path_services})

            shared = {"affected_count": context.total_affected, "change_type": context.change_type}
            logger.handoff("orchestrator", "sla_guardian", shared)
            logger.handoff("orchestrator", "compliance", shared)
            with ThreadPoolExecutor(max_workers=2, thread_name_prefix="impact-specialist") as pool:
                sla_future = pool.submit(self.sla_guardian.analyze, context.affected_systems, context.change_description, context)
                compliance_future = pool.submit(self.compliance.analyze, context.change_description, context.change_type, context.affected_systems, context)
                sla, compliance = sla_future.result(), compliance_future.result()

            context.sla_risks = sla["sla_risks"]
            context.total_penalty_exposure = sla["total_penalty_exposure"]
            context.requires_approval_from = sla["requires_approval_from"]
            step = costs.record("sla_guardian", "assess_contracts", 300, 520)
            logger.log("sla_guardian", "assess_contracts", duration_ms=sla["duration_ms"], tokens=820, cost=step["cost_usd"], output_data={"risks": len(context.sla_risks), "exposure": context.total_penalty_exposure})

            context.compliance_flags = compliance["compliance_flags"]
            context.requires_compliance_review = compliance["requires_compliance_review"]
            context.compliance_review_timeline_days = compliance["compliance_review_timeline_days"]
            step = costs.record("compliance", "map_controls", 360, 620)
            logger.log("compliance", "map_controls", duration_ms=compliance["duration_ms"], tokens=980, cost=step["cost_usd"], output_data={"flags": len(context.compliance_flags), "review": context.requires_compliance_review})

            context.review_notes = self._review(context, discovery)
            context.decision_status, quality_gate = self._decision(context, discovery)
            logger.log("orchestrator", "review", output_data={"notes": context.review_notes, "quality_gate": quality_gate, "decision": context.decision_status})
            logger.handoff("orchestrator", "reporter", {"affected": context.total_affected, "risks": len(context.sla_risks), "flags": len(context.compliance_flags)})

            context.total_duration_ms = (time.perf_counter() - started) * 1000
            report = self.reporter.synthesize(context, allow_external_tts=allow_external_tts)
            step = costs.record("reporter", "synthesize", 760, 1100)
            logger.log("reporter", "synthesize", duration_ms=report["duration_ms"], tokens=1860, cost=step["cost_usd"], output_data={"voice_status": report["voice_status"], "written": True})

            context.total_duration_ms = (time.perf_counter() - started) * 1000
            context.completed_at = _now()
            cost_summary = costs.summary()
            context.total_cost_usd = cost_summary["total_cost_usd"]
            metadata = logger.finalize(
                "completed",
                {"affected": context.total_affected, "penalty": context.total_penalty_exposure, "flags": len(context.compliance_flags)},
                quality_gate=quality_gate,
            )
            return {
                "status": "success", "run_id": context.run_id, "change_description": context.change_description,
                "change_type": context.change_type, "context": context.to_dict(), "reports": report,
                "cost_summary": cost_summary, "metadata": metadata, "agent_trace": self._trace(logger.steps),
            }
        except Exception as exc:
            context.review_notes = f"Pipeline error: {exc}"
            logger.log("orchestrator", "error", output_data={"error": str(exc)})
            logger.finalize("error", {"error": str(exc)}, quality_gate="failed")
            return {"status": "error", "error": str(exc), "change_description": change_description, "partial_context": context.to_dict()}

    @staticmethod
    def _review(context: AgentContext, discovery: dict[str, Any]) -> str:
        if discovery["status"] == "no_match":
            return "No known service matched the description; validate naming or enrich the dependency catalog."
        concerns = []
        if context.total_affected and not context.sla_risks:
            concerns.append("No SLA exposure identified")
        if context.change_type in {"data_migration", "policy_change"} and not context.compliance_flags:
            concerns.append("No compliance controls triggered")
        return "; ".join(concerns) if concerns else "Specialist outputs are complete and internally consistent."

    @staticmethod
    def _decision(context: AgentContext, discovery: dict[str, Any]) -> tuple[str, str]:
        if discovery["status"] == "no_match":
            return "manual_validation_required", "needs_review"
        if any(flag["is_blocking"] for flag in context.compliance_flags):
            return "blocked", "blocked"
        if context.requires_approval_from:
            return "approval_required", "needs_review"
        return "standard_review", "passed"

    @staticmethod
    def _trace(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{"step": item["step_number"], "agent": item["agent"], "action": item["action"], "duration_ms": item["duration_ms"], "cost_usd": item["cost_usd"], "output": item["output_summary"]} for item in steps]
