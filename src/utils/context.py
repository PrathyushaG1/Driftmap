"""Shared state and deterministic change-intent classification."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import json
import re
from typing import Any


_DATA = Path(__file__).resolve().parents[1] / "data"


@dataclass
class AgentContext:
    change_description: str = ""
    change_type: str = "unknown"
    affected_systems: list[dict[str, Any]] = field(default_factory=list)
    total_affected: int = 0
    critical_path_services: list[str] = field(default_factory=list)
    sla_risks: list[dict[str, Any]] = field(default_factory=list)
    total_penalty_exposure: float = 0
    requires_approval_from: list[str] = field(default_factory=list)
    compliance_flags: list[dict[str, Any]] = field(default_factory=list)
    requires_compliance_review: bool = False
    compliance_review_timeline_days: int = 0
    review_notes: str = ""
    decision_status: str = "analysis_complete"
    written_report: str = ""
    spoken_report: str = ""
    audio_url: str = ""
    run_id: str = ""
    started_at: str = ""
    completed_at: str = ""
    total_duration_ms: float = 0
    total_cost_usd: float = 0
    session_history: list[dict[str, Any]] = field(default_factory=list)
    matched_pattern_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ChangeTypeClassifier:
    """Classify intent, preferring explicit enterprise rules over loose keywords."""

    KEYWORDS = {
        "data_migration": ("migrat", "data transfer", "region", "datacenter"),
        "policy_change": ("policy", "password", "2fa", "mfa", "retention", "privacy"),
        "sla_change": ("sla", "availability", "fulfillment"),
        "api_deprecation": ("deprecat", "endpoint", "api version", "legacy api", "disable api"),
        "workflow_change": ("workflow", "webhook", "merge", "approval", "automation"),
    }

    @classmethod
    def classify(cls, description: str) -> str:
        normalized = description.casefold()
        patterns = json.loads((_DATA / "change-patterns.json").read_text(encoding="utf-8"))["patterns"]
        for pattern in patterns:
            if any(re.search(rule, normalized) for rule in pattern["match"]):
                return pattern["change_type"]
        scores = {name: sum(term in normalized for term in terms) for name, terms in cls.KEYWORDS.items()}
        winner = max(scores, key=scores.get)
        return winner if scores[winner] else "workflow_change"

    @staticmethod
    def get_delegation_plan(change_type: str) -> dict[str, Any]:
        weights = {
            "api_deprecation": (0.45, 0.35, 0.20),
            "policy_change": (0.25, 0.15, 0.60),
            "data_migration": (0.35, 0.25, 0.40),
            "sla_change": (0.30, 0.55, 0.15),
            "workflow_change": (0.35, 0.30, 0.35),
        }
        discovery, sla, compliance = weights.get(change_type, weights["workflow_change"])
        return {
            "parallel_after_discovery": ["sla_guardian", "compliance"],
            "weights": {"discovery": discovery, "sla_guardian": sla, "compliance": compliance},
        }
