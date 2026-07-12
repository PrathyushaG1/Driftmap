"""Append-only JSONL traces and per-run metadata."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from threading import Lock
from typing import Any
from uuid import uuid4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentLogger:
    def __init__(self, log_dir: str | Path | None = None):
        self.log_dir = Path(log_dir) if log_dir else Path(__file__).resolve().parents[2] / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + uuid4().hex[:6]
        self.log_file = self.log_dir / f"run_{self.run_id}.jsonl"
        self.metadata_file = self.log_dir / f"run_{self.run_id}_meta.json"
        self._lock = Lock()
        self.steps: list[dict[str, Any]] = []
        self.started_at = _now()
        self._write_meta("running")

    def log(self, agent: str, action: str, *, duration_ms: float = 0, tokens: int = 0, cost: float = 0, input_data: Any = None, output_data: Any = None, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        with self._lock:
            entry = {
                "timestamp": _now(), "step_number": len(self.steps) + 1, "agent": agent, "action": action,
                "duration_ms": round(duration_ms, 2), "tokens_used": tokens, "cost_usd": round(cost, 6),
                "input_summary": self._compact(input_data), "output_summary": self._compact(output_data),
                "metadata": metadata or {},
            }
            self.steps.append(entry)
            with self.log_file.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
            return entry

    def handoff(self, source: str, destination: str, context: Any) -> dict[str, Any]:
        return self.log(f"{source}→{destination}", "handoff", output_data=context, metadata={"handoff": True, "from": source, "to": destination})

    def finalize(self, status: str, final_output: Any = None, *, quality_gate: str = "unknown") -> dict[str, Any]:
        return self._write_meta(status, final_output, quality_gate=quality_gate)

    def _write_meta(self, status: str, final_output: Any = None, *, quality_gate: str = "pending") -> dict[str, Any]:
        meta = {
            "run_id": self.run_id, "started_at": self.started_at, "updated_at": _now(), "status": status,
            "quality_gate": quality_gate,
            "total_steps": len(self.steps), "total_cost_usd": round(sum(step["cost_usd"] for step in self.steps), 4),
            "total_tokens": sum(step["tokens_used"] for step in self.steps),
            "agents_involved": sorted({step["agent"] for step in self.steps}), "final_output_summary": self._compact(final_output),
        }
        self.metadata_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return meta

    @staticmethod
    def _compact(value: Any, limit: int = 500) -> Any:
        if value is None:
            return None
        encoded = json.dumps(value, default=str)
        encoded = re.sub(
            r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*[^\s\"',}]+",
            r"\1=[REDACTED]",
            encoded,
        )
        if len(encoded) > limit:
            return encoded[:limit] + "…"
        try:
            return json.loads(encoded)
        except json.JSONDecodeError:
            return encoded
