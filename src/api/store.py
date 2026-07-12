"""Durable file-backed run repository for the API surface."""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any


_RUN_ID = re.compile(r"^[A-Za-z0-9_-]{8,80}$")


class RunRepository:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, result: dict[str, Any]) -> None:
        run_id = result["run_id"]
        if not _RUN_ID.fullmatch(run_id):
            raise ValueError("Invalid run ID")
        destination = self.root / f"{run_id}.json"
        temporary = destination.with_suffix(".tmp")
        temporary.write_text(json.dumps(result, indent=2), encoding="utf-8")
        temporary.replace(destination)

    def get(self, run_id: str) -> dict[str, Any] | None:
        if not _RUN_ID.fullmatch(run_id):
            return None
        path = self.root / f"{run_id}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def list(self, limit: int = 20) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for path in sorted(self.root.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True)[:limit]:
            result = json.loads(path.read_text(encoding="utf-8"))
            context = result["context"]
            records.append({
                "run_id": result["run_id"],
                "change_description": result["change_description"],
                "change_type": result["change_type"],
                "completed_at": context["completed_at"],
                "affected": context["total_affected"],
                "sla_risks": len(context["sla_risks"]),
                "penalty": context["total_penalty_exposure"],
                "compliance_flags": len(context["compliance_flags"]),
                "decision_status": context["decision_status"],
            })
        return records
