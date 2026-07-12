"""Transparent estimated token cost and latency accounting."""
from __future__ import annotations

import time
from typing import Any


class CostTracker:
    RATES = {"input": 0.01, "output": 0.03}

    def __init__(self):
        self.started = time.perf_counter()
        self.steps: list[dict[str, Any]] = []

    def record(self, agent: str, action: str, tokens_in: int, tokens_out: int) -> dict[str, Any]:
        cost = tokens_in / 1000 * self.RATES["input"] + tokens_out / 1000 * self.RATES["output"]
        step = {"agent": agent, "action": action, "tokens_in": tokens_in, "tokens_out": tokens_out, "cost_usd": round(cost, 6)}
        self.steps.append(step)
        return step

    def summary(self) -> dict[str, Any]:
        elapsed = time.perf_counter() - self.started
        cost = sum(step["cost_usd"] for step in self.steps)
        return {
            "total_duration_seconds": round(elapsed, 3),
            "total_tokens": sum(step["tokens_in"] + step["tokens_out"] for step in self.steps),
            "total_cost_usd": round(cost, 4),
            "steps": self.steps,
            "on_target": elapsed < 180 and cost < 0.50,
            "cost_basis": "estimated GPT-4-turbo-equivalent rates; deterministic prototype uses no LLM API",
        }
