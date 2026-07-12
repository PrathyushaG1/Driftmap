"""Discovery specialist: resolve intent and map the technical blast radius."""
from __future__ import annotations

import time
from typing import Any

from src.utils.catalog import ChangeCatalog
from src.utils.context import AgentContext
from src.utils.graph_loader import DependencyGraph, get_graph


class DiscoveryAgent:
    def __init__(self, graph: DependencyGraph | None = None, catalog: ChangeCatalog | None = None):
        self.graph = graph or get_graph()
        self.catalog = catalog or ChangeCatalog()

    def analyze(self, change_description: str, context: AgentContext) -> dict[str, Any]:
        started = time.perf_counter()
        pattern = self.catalog.match(change_description)
        service_id = pattern["anchor"] if pattern else self.graph.find_service_in_text(change_description)
        if not service_id:
            return {"status": "no_match", "affected_systems": [], "total_affected": 0, "critical_path_services": [], "duration_ms": self._elapsed(started)}

        target = self.graph.get_service(service_id)
        if pattern:
            context.matched_pattern_id = pattern["id"]
            traversed = {item["service_id"]: item for item in self.graph.traverse(service_id, max_depth=6)}
            affected = []
            for scoped_id in pattern["affected"]:
                if scoped_id == service_id:
                    affected.append(self.graph.describe_impact(scoped_id, 0, [service_id]))
                elif scoped_id in traversed:
                    affected.append(traversed[scoped_id])
                else:
                    affected.append(self.graph.describe_impact(scoped_id, 1, [service_id, scoped_id]))
            critical = pattern["critical"]
        else:
            affected = self.graph.traverse_impact(service_id, max_depth=3, limit=15)
            critical = [item["service_id"] for item in affected if item["tier"] == "critical" and item["criticality"] == "hard"]

        return {
            "status": "success",
            "target_service": {"id": service_id, "name": target["name"], "team": target["team"], "tier": target["tier"]},
            "affected_systems": affected,
            "total_affected": len(affected),
            "critical_path_services": list(dict.fromkeys(critical)),
            "severity_breakdown": {level: sum(item["impact_severity"] == level for item in affected) for level in ("critical", "high", "medium", "low")},
            "duration_ms": self._elapsed(started),
        }

    @staticmethod
    def _elapsed(started: float) -> float:
        return round((time.perf_counter() - started) * 1000, 2)
