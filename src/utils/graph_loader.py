"""Validated in-memory enterprise dependency graph."""
from __future__ import annotations

from collections import deque
import json
from pathlib import Path
from typing import Any


class DependencyGraph:
    def __init__(self, graph_path: str | Path | None = None):
        path = Path(graph_path) if graph_path else Path(__file__).resolve().parents[1] / "data" / "dependency-graph.json"
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.services = {service["id"]: service for service in self.data["services"]}
        self.outgoing: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        self.incoming: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        for edge in self.data["dependencies"]:
            if edge["from"] not in self.services or edge["to"] not in self.services:
                raise ValueError(f"Unknown service in edge: {edge}")
            self.outgoing.setdefault(edge["from"], []).append((edge["to"], edge))
            self.incoming.setdefault(edge["to"], []).append((edge["from"], edge))

    def get_service(self, service_id: str) -> dict[str, Any] | None:
        return self.services.get(service_id)

    def find_service_in_text(self, text: str) -> str | None:
        normalized = text.casefold().replace("_", "-")
        candidates: list[tuple[int, str]] = []
        for service_id, service in self.services.items():
            aliases = {service_id.replace("-", " "), service["name"].casefold()}
            aliases |= {alias.removesuffix(" service").removesuffix(" api") for alias in aliases}
            for alias in aliases:
                if len(alias) >= 4 and alias in normalized:
                    candidates.append((len(alias), service_id))
        return max(candidates)[1] if candidates else None

    def traverse(self, service_id: str, max_depth: int = 4, limit: int | None = None) -> list[dict[str, Any]]:
        if service_id not in self.services:
            return []
        queue = deque([service_id])
        depth = {service_id: 0}
        paths = {service_id: [service_id]}
        affected: list[dict[str, Any]] = []
        while queue and (limit is None or len(affected) < limit):
            current = queue.popleft()
            if depth[current] >= max_depth:
                continue
            for neighbor, edge in self.outgoing.get(current, []):
                if neighbor in depth:
                    continue
                depth[neighbor] = depth[current] + 1
                paths[neighbor] = [*paths[current], neighbor]
                queue.append(neighbor)
                affected.append(self.describe_impact(neighbor, depth[neighbor], paths[neighbor], edge))
                if limit is not None and len(affected) >= limit:
                    break
        return affected

    def traverse_impact(self, service_id: str, max_depth: int = 3, limit: int = 15) -> list[dict[str, Any]]:
        """Traverse callers and runtime dependencies to estimate full blast radius."""
        if service_id not in self.services:
            return []
        queue = deque([service_id])
        depth = {service_id: 0}
        paths = {service_id: [service_id]}
        affected: list[dict[str, Any]] = []
        while queue and len(affected) < limit:
            current = queue.popleft()
            if depth[current] >= max_depth:
                continue
            incident = [
                (neighbor, {**edge, "type": f"caller_via_{edge['type']}"})
                for neighbor, edge in self.incoming.get(current, [])
            ]
            incident.extend(self.outgoing.get(current, []))
            for neighbor, edge in incident:
                if neighbor in depth:
                    continue
                depth[neighbor] = depth[current] + 1
                paths[neighbor] = [*paths[current], neighbor]
                queue.append(neighbor)
                affected.append(self.describe_impact(neighbor, depth[neighbor], paths[neighbor], edge))
                if len(affected) >= limit:
                    break
        return affected

    def describe_impact(self, service_id: str, distance: int, path: list[str], edge: dict[str, Any] | None = None) -> dict[str, Any]:
        service = self.services[service_id]
        edge = edge or {"type": "policy_scope", "criticality": "hard" if service["tier"] == "critical" else "soft"}
        severity = self._severity(service["tier"], edge["criticality"], distance)
        return {
            "service_id": service_id,
            "service_name": service["name"],
            "distance_from_change": distance,
            "impact_path": path,
            "dependency_type": edge["type"],
            "criticality": edge["criticality"],
            "team_owner": service["team"],
            "tier": service["tier"],
            "slas": service.get("slas", []),
            "compliance_tags": service.get("compliance_tags", []),
            "description": service.get("description", ""),
            "impact_severity": severity,
        }

    @staticmethod
    def _severity(tier: str, criticality: str, distance: int) -> str:
        if tier == "critical" and criticality == "hard" and distance <= 2:
            return "critical"
        if criticality == "hard" or (tier in {"critical", "high"} and distance <= 2):
            return "high"
        if tier in {"critical", "high", "medium"} and distance <= 3:
            return "medium"
        return "low"

    def statistics(self) -> dict[str, Any]:
        return {
            "total_services": len(self.services),
            "total_dependencies": sum(map(len, self.outgoing.values())),
            "teams": sorted({service["team"] for service in self.services.values()}),
        }


_graph: DependencyGraph | None = None


def get_graph() -> DependencyGraph:
    global _graph
    _graph = _graph or DependencyGraph()
    return _graph
