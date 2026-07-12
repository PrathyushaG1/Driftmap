"""Run the named evaluation set and save reproducible evidence."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agents.orchestrator import OrchestratorAgent  # noqa: E402


def main() -> int:
    scenarios = json.loads((ROOT / "src/data/eval-set.json").read_text(encoding="utf-8"))["eval_scenarios"]
    evidence = {"generated_at": datetime.now(timezone.utc).isoformat(), "scenarios": []}
    for scenario in scenarios:
        started = time.perf_counter()
        result = OrchestratorAgent(log_dir=ROOT / "logs/eval").process_change(scenario["input"])
        ctx, expected = result.get("context", {}), scenario["expected"]
        checks = {
            "affected_count": ctx.get("total_affected") == expected["affected_count"],
            "sla_risk_count": len(ctx.get("sla_risks", [])) == expected["sla_risk_count"],
            "penalty_exposure": ctx.get("total_penalty_exposure") == expected["total_penalty_exposure"],
            "compliance_flags": len(ctx.get("compliance_flags", [])) == expected["compliance_flag_count"],
        }
        row = {
            "id": scenario["id"], "name": scenario["name"], "passed": result.get("status") == "success" and all(checks.values()),
            "checks": checks, "actual": {"affected": ctx.get("total_affected"), "sla_risks": len(ctx.get("sla_risks", [])), "penalty": ctx.get("total_penalty_exposure"), "compliance_flags": len(ctx.get("compliance_flags", []))},
            "duration_seconds": round(time.perf_counter() - started, 3),
        }
        evidence["scenarios"].append(row)
        print(f"{'PASS' if row['passed'] else 'FAIL'} {scenario['id']} · {scenario['name']}")
    passed = sum(row["passed"] for row in evidence["scenarios"])
    evidence["summary"] = {"passed": passed, "total": len(scenarios), "pass_rate": passed / len(scenarios)}
    output = ROOT / "proof/eval-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(f"\n{passed}/{len(scenarios)} passed · evidence: {output}")
    return 0 if passed == len(scenarios) else 1


if __name__ == "__main__":
    raise SystemExit(main())
