"""Compliance specialist: map a change to regulatory controls and actions."""
from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Any

from src.utils.catalog import ChangeCatalog
from src.utils.context import AgentContext


class ComplianceAgent:
    REVIEWERS = {"GDPR": "Data Protection Officer", "SOC2": "Security Team", "PCI-DSS": "PCI Compliance Officer", "HIPAA": "HIPAA Privacy Officer"}

    def __init__(self, catalog: ChangeCatalog | None = None):
        self.catalog = catalog or ChangeCatalog()
        path = Path(__file__).resolve().parents[1] / "data" / "compliance-frameworks.json"
        self.frameworks = json.loads(path.read_text(encoding="utf-8"))["frameworks"]

    def analyze(self, change_description: str, change_type: str, affected_systems: list[dict[str, Any]], context: AgentContext) -> dict[str, Any]:
        started = time.perf_counter()
        pattern = self.catalog.match(change_description)
        rules = pattern["compliance"] if pattern else self._generic_rules(change_description, affected_systems)
        flags = [self._build_flag(rule, affected_systems) for rule in rules]
        violations = sum(flag["risk_level"] == "violation" for flag in flags)
        return {
            "status": "success", "compliance_flags": flags, "total_flags": len(flags), "violation_count": violations,
            "at_risk_count": len(flags) - violations, "requires_compliance_review": bool(violations),
            "compliance_review_timeline_days": 10 if violations >= 3 else 5 if violations else 3 if flags else 0,
            "reviewers_required": sorted({flag["reviewer"] for flag in flags}),
            "frameworks_checked": sorted({flag["framework_key"] for flag in flags}),
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }

    def _build_flag(self, rule: dict[str, Any], affected: list[dict[str, Any]]) -> dict[str, Any]:
        framework = self.frameworks[rule["framework_key"]]
        requirement = next(item for item in framework["requirements"] if item["id"] == rule["requirement_id"])
        severity = {"at_risk": 1, "violation": 2}
        risk_level = max(
            (rule["risk_level"], requirement["risk_level"]),
            key=lambda value: severity.get(value, 0),
        )
        tagged = [item["service_name"] for item in affected if rule["framework_key"] in item.get("compliance_tags", [])]
        actions = [f"Document controls for {requirement['name']}", "Attach evidence to the change record", f"Obtain review from {self.REVIEWERS[rule['framework_key']]}" ]
        return {
            "framework": framework["name"], "framework_key": rule["framework_key"], "requirement_id": requirement["id"],
            "requirement": requirement["name"], "description": requirement["description"], "risk_level": risk_level,
            "affected_systems": tagged[:5] or [item["service_name"] for item in affected[:3]], "required_actions": actions,
            "reviewer": self.REVIEWERS[rule["framework_key"]], "is_blocking": risk_level == "violation",
        }

    @staticmethod
    def _generic_rules(description: str, affected: list[dict[str, Any]]) -> list[dict[str, Any]]:
        text = description.casefold()
        rules: list[dict[str, Any]] = []
        tags = {tag for item in affected for tag in item.get("compliance_tags", [])}
        if "GDPR" in tags and any(word in text for word in ("data", "user", "privacy", "retention")):
            rules.append({"framework_key": "GDPR", "requirement_id": "GDPR-8", "risk_level": "at_risk"})
        if "SOC2" in tags and any(word in text for word in ("change", "deploy", "api", "access")):
            rules.append({"framework_key": "SOC2", "requirement_id": "SOC2-3", "risk_level": "at_risk"})
        if "PCI-DSS" in tags and any(word in text for word in ("payment", "card", "api", "billing")):
            rules.append({"framework_key": "PCI-DSS", "requirement_id": "PCI-3", "risk_level": "at_risk"})
        if "HIPAA" in tags and any(word in text for word in ("health", "medical", "phi", "data")):
            rules.append({"framework_key": "HIPAA", "requirement_id": "HIPAA-4", "risk_level": "at_risk"})
        return rules[:4]
