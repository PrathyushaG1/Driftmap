"""SLA specialist: quantify commitments, exposure, and approvals."""
from __future__ import annotations

import time
from typing import Any

from src.utils.catalog import ChangeCatalog
from src.utils.context import AgentContext
from src.utils.graph_loader import DependencyGraph, get_graph


class SLAGuardianAgent:
    def __init__(self, graph: DependencyGraph | None = None, catalog: ChangeCatalog | None = None):
        self.graph = graph or get_graph()
        self.catalog = catalog or ChangeCatalog()

    def analyze(self, affected_systems: list[dict[str, Any]], change_description: str, context: AgentContext) -> dict[str, Any]:
        started = time.perf_counter()
        pattern = self.catalog.match(change_description)
        if pattern:
            risks = [self._build_risk(item) for item in pattern["sla_risks"]]
        else:
            destructive = any(word in change_description.casefold() for word in ("disable", "deprecat", "migrat", "delete", "retire"))
            risks = []
            for system in affected_systems:
                if system["tier"] not in {"critical", "high"} or not system.get("slas"):
                    continue
                sla = system["slas"][0]
                penalty = min(sla.get("penalty_per_hour", 0), 10000)
                risks.append(self._build_risk({"service_id": system["service_id"], "sla_type": sla["type"], "risk_level": "at_risk" if destructive else "monitored", "penalty": penalty}))
                if len(risks) == 3:
                    break
        total = sum(risk["penalty_exposure_usd"] for risk in risks)
        return {
            "status": "success", "sla_risks": risks, "total_risks": len(risks), "total_penalty_exposure": total,
            "requires_approval_from": self._approvers(total), "approval_level": self._level(total),
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }

    def _build_risk(self, rule: dict[str, Any]) -> dict[str, Any]:
        service = self.graph.get_service(rule["service_id"])
        sla = next((item for item in service.get("slas", []) if item["type"] == rule["sla_type"]), service.get("slas", [{}])[0])
        owner = service["team"]
        level = rule["risk_level"]
        mitigation = {
            "breach_likely": f"Use a maintenance window and notify {owner} 48 hours in advance",
            "at_risk": f"Prepare rollback and place {owner} on standby",
            "monitored": "Monitor SLOs for two hours after deployment",
        }[level]
        return {
            "service": service["name"], "service_id": service["id"], "sla_type": rule["sla_type"],
            "current_commitment": sla.get("commitment", "Contractual commitment"), "risk_level": level,
            "estimated_downtime_hours": {"breach_likely": 2, "at_risk": 1, "monitored": 0.5}[level],
            "penalty_exposure_usd": rule["penalty"], "mitigation": mitigation,
            "is_customer_facing": service["tier"] == "critical", "team_owner": owner,
        }

    @staticmethod
    def _approvers(total: float) -> list[str]:
        if total >= 50000:
            return ["Team Lead", "Engineering Manager", "VP Engineering"]
        if total >= 20000:
            return ["Team Lead", "Engineering Manager"]
        if total > 0:
            return ["Team Lead"]
        return []

    @staticmethod
    def _level(total: float) -> str:
        return "critical" if total >= 50000 else "high" if total >= 20000 else "medium" if total >= 5000 else "low" if total else "none"
