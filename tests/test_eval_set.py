import json
from pathlib import Path

import pytest

from src.agents.orchestrator import OrchestratorAgent


EVAL_PATH = Path(__file__).resolve().parents[1] / "src" / "data" / "eval-set.json"


def _scenarios():
    if not EVAL_PATH.exists():
        return []
    return json.loads(EVAL_PATH.read_text(encoding="utf-8"))["eval_scenarios"]


@pytest.mark.parametrize("scenario", _scenarios(), ids=lambda item: item["id"])
def test_named_eval_scenario_matches_expected_contract(scenario, tmp_path):
    engine = OrchestratorAgent(log_dir=tmp_path / scenario["id"] / "logs", audio_dir=tmp_path / "audio")
    result = engine.process_change(scenario["input"])
    assert result["status"] == "success"

    context = result["context"]
    expected = scenario["expected"]
    assert context["change_type"] == scenario["change_type"]
    assert context["total_affected"] == expected["affected_count"]
    assert len(context["sla_risks"]) == expected["sla_risk_count"]
    assert context["total_penalty_exposure"] == expected["total_penalty_exposure"]
    assert len(context["compliance_flags"]) == expected["compliance_flag_count"]
    assert set(expected["critical_path_services"]).issubset(context["critical_path_services"])
    checked = {flag["framework_key"] for flag in context["compliance_flags"]}
    assert checked.issubset(set(expected["primary_frameworks"])) or not checked
