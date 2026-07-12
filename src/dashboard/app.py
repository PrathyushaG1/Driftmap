"""DRIFTMAP management console."""
from __future__ import annotations

import os
from pathlib import Path
import sys

import streamlit as st


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.orchestrator import OrchestratorAgent  # noqa: E402
from src.utils.graph_loader import get_graph  # noqa: E402
from src.utils.security import access_allowed  # noqa: E402


st.set_page_config(page_title="DRIFTMAP · Change Intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
:root { --ink:#e8edf5; --muted:#8d99aa; --panel:#101722; --line:#263142; --cyan:#5eead4; --amber:#fbbf24; }
.stApp { background: radial-gradient(circle at 70% -20%, #143045 0, #0a1018 36%, #070b11 80%); color:var(--ink); }
[data-testid="stSidebar"] { background:#090e15; border-right:1px solid var(--line); }
.block-container { max-width:1500px; padding-top:2rem; }
.hero { border:1px solid var(--line); background:linear-gradient(135deg,rgba(16,23,34,.95),rgba(12,28,40,.8)); border-radius:18px; padding:26px 30px; margin-bottom:20px; }
.eyebrow { color:var(--cyan); letter-spacing:.16em; text-transform:uppercase; font:600 12px/1.4 monospace; }
.hero h1 { font-size:42px; margin:8px 0 4px; letter-spacing:-.04em; }
.hero p { color:var(--muted); margin:0; max-width:820px; }
.agent-row { display:flex; gap:8px; flex-wrap:wrap; margin-top:18px; }
.agent { border:1px solid #2e4055; border-radius:999px; padding:6px 11px; font:12px monospace; color:#bfdbfe; background:#0b1520; }
[data-testid="stMetric"] { background:rgba(16,23,34,.9); border:1px solid var(--line); border-radius:14px; padding:14px 16px; }
[data-testid="stMetricValue"] { color:var(--cyan); }
.stButton>button { border-radius:10px; border-color:#314156; }
.stButton>button[kind="primary"] { background:var(--cyan); color:#061014; border:none; font-weight:800; }
.trace { border-left:2px solid #334155; padding:2px 0 14px 18px; margin-left:7px; }
.trace strong { color:#c4f1eb; font-family:monospace; }
.small { color:var(--muted); font-size:12px; }
</style>
""", unsafe_allow_html=True)


EXAMPLES = [
    "Deprecate Payments API v1",
    "Change password policy to 16 characters",
    "Migrate user data to EU region",
    "Update webhook timeout from 30s to 10s",
    "Disable legacy mobile API endpoints",
]


def init_state() -> None:
    st.session_state.setdefault("history", [])
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("change", EXAMPLES[0])
    st.session_state.setdefault("engine", OrchestratorAgent())


def run(change: str) -> None:
    if not change.strip():
        st.warning("Describe a proposed change first.")
        return
    with st.status("Agency analyzing enterprise impact…", expanded=True) as status:
        st.write("◈ Orchestrator classified the change and built a delegation plan")
        result = st.session_state.engine.process_change(
            change,
            st.session_state.history,
            allow_external_tts=st.session_state.get("voice_consent", False),
        )
        if result["status"] == "success":
            st.write("↳ Discovery mapped the dependency blast radius")
            st.write("↳ SLA Guardian and Compliance ran in parallel")
            st.write("↳ Reporter assembled written and spoken briefings")
            status.update(label="Analysis complete", state="complete", expanded=False)
        else:
            status.update(label="Analysis failed", state="error")
    st.session_state.result = result
    if result["status"] == "success":
        ctx = result["context"]
        st.session_state.history.append({
            "change": change, "run_id": result["run_id"], "affected": ctx["total_affected"],
            "penalty": ctx["total_penalty_exposure"], "flags": len(ctx["compliance_flags"]),
        })
        st.session_state.history = st.session_state.history[-10:]


def render_sidebar() -> None:
    graph = get_graph().statistics()
    with st.sidebar:
        st.markdown("## ◈ DRIFTMAP")
        st.caption("ENTERPRISE CHANGE INTELLIGENCE")
        st.divider()
        st.markdown("**Agency status**")
        for label in ("Orchestrator", "Discovery", "SLA Guardian", "Compliance", "Reporter"):
            st.markdown(f"<span style='color:#5eead4'>●</span> &nbsp; {label}", unsafe_allow_html=True)
        st.divider()
        col1, col2 = st.columns(2)
        col1.metric("Services", graph["total_services"])
        col2.metric("Edges", graph["total_dependencies"])
        st.divider()
        st.markdown("**Recent runs**")
        if not st.session_state.history:
            st.caption("No analyses yet")
        for item in reversed(st.session_state.history):
            with st.expander(item["change"][:38]):
                st.caption(item["run_id"])
                st.write(f"{item['affected']} systems · ${item['penalty']:,.0f} · {item['flags']} flags")


def metric_strip(result: dict) -> None:
    ctx = result["context"]
    cols = st.columns(5)
    cols[0].metric("Affected systems", ctx["total_affected"])
    cols[1].metric("SLA risks", len(ctx["sla_risks"]))
    cols[2].metric("Penalty exposure", f"${ctx['total_penalty_exposure']:,.0f}")
    cols[3].metric("Compliance flags", len(ctx["compliance_flags"]))
    cols[4].metric("Agency cost", f"${result['cost_summary']['total_cost_usd']:.3f}", f"{result['cost_summary']['total_duration_seconds']:.2f}s")


def render_result(result: dict) -> None:
    if result["status"] != "success":
        st.error(result.get("error", "Analysis failed"))
        return
    metric_strip(result)
    st.markdown("<br>", unsafe_allow_html=True)
    ctx, reports = result["context"], result["reports"]
    report_tab, systems_tab, risk_tab, trace_tab, raw_tab = st.tabs(["Executive report", "Blast radius", "Risk controls", "Agent trace", "JSON output"])
    with report_tab:
        left, right = st.columns([1.65, 1], gap="large")
        with left:
            st.markdown(reports["written_report"])
        with right:
            st.markdown("### Spoken briefing")
            st.info(reports["spoken_report"])
            if reports.get("audio_path") and Path(reports["audio_path"]).exists():
                st.audio(reports["audio_path"])
            else:
                st.caption("Text fallback active · add ELEVENLABS_API_KEY to generate MP3 audio")
            st.markdown("### Decision gate")
            if ctx["decision_status"] == "manual_validation_required":
                st.error("MANUAL VALIDATION REQUIRED · No known service matched; do not proceed")
            elif ctx["decision_status"] == "blocked":
                st.error("BLOCKED · Resolve compliance violations before deployment")
            elif ctx["decision_status"] == "approval_required":
                st.warning("APPROVAL REQUIRED · Contractual exposure detected")
            else:
                st.success("STANDARD REVIEW · No blocking controls detected")
    with systems_tab:
        if ctx["affected_systems"]:
            st.dataframe([{
                "Service": item["service_name"], "Severity": item["impact_severity"].upper(),
                "Team": item["team_owner"], "Distance": item["distance_from_change"],
                "Dependency": item["dependency_type"], "Path": " → ".join(item["impact_path"]),
            } for item in ctx["affected_systems"]], width="stretch", hide_index=True)
            if ctx["critical_path_services"]:
                st.warning("Critical path: " + " · ".join(ctx["critical_path_services"]))
        else:
            st.info("No known dependency matched. Enrich the service catalog or use a recognized service name.")
    with risk_tab:
        left, right = st.columns(2)
        with left:
            st.markdown("### SLA exposure")
            for risk in ctx["sla_risks"]:
                with st.expander(f"{risk['service']} · ${risk['penalty_exposure_usd']:,.0f}"):
                    st.write(f"**{risk['risk_level'].replace('_', ' ').title()}** against {risk['current_commitment']}")
                    st.write(risk["mitigation"])
            if not ctx["sla_risks"]:
                st.success("No SLA exposure")
        with right:
            st.markdown("### Compliance controls")
            for flag in ctx["compliance_flags"]:
                with st.expander(f"{flag['framework_key']} {flag['requirement_id']} · {flag['risk_level']}"):
                    st.write(flag["description"])
                    st.write("Reviewer: **" + flag["reviewer"] + "**")
                    for action in flag["required_actions"]:
                        st.write("- " + action)
            if not ctx["compliance_flags"]:
                st.success("No controls triggered")
    with trace_tab:
        for step in result["agent_trace"]:
            st.markdown(f"<div class='trace'><strong>{step['step']:02d} · {step['agent']}</strong><br>{step['action']}<br><span class='small'>{step['duration_ms']:.2f}ms · ${step['cost_usd']:.4f}</span></div>", unsafe_allow_html=True)
    with raw_tab:
        st.json(result)


def main() -> None:
    configured_token = os.getenv("DRIFTMAP_ACCESS_TOKEN")
    if os.getenv("PORT") and not configured_token:
        st.error("Deployment blocked: configure DRIFTMAP_ACCESS_TOKEN before exposing this dashboard.")
        st.stop()
    if configured_token:
        supplied_token = st.text_input("Access token", type="password", help="Required for deployed instances")
        if not access_allowed(configured_token, supplied_token):
            st.warning("This DRIFTMAP deployment is access-controlled.")
            st.stop()
    init_state()
    render_sidebar()
    st.markdown("""
    <section class="hero">
      <div class="eyebrow">AI agency · change intelligence</div>
      <h1>See every drift before it becomes a disaster.</h1>
      <p>One proposed change in. A dependency map, contractual exposure, regulatory controls, and an executive briefing out.</p>
      <div class="agent-row"><span class="agent">ORCHESTRATOR</span><span class="agent">DISCOVERY</span><span class="agent">SLA GUARDIAN</span><span class="agent">COMPLIANCE</span><span class="agent">REPORTER</span></div>
    </section>
    """, unsafe_allow_html=True)
    st.markdown("### Analyze a proposed change")
    st.selectbox("Demo scenario", ["Custom"] + EXAMPLES, key="scenario", label_visibility="collapsed", on_change=lambda: st.session_state.update(change=st.session_state.scenario) if st.session_state.scenario != "Custom" else None)
    st.text_area("Change description", key="change", height=105, placeholder="e.g. Deprecate Payments API v1 next Friday")
    st.checkbox(
        "Send this run's spoken summary to ElevenLabs",
        key="voice_consent",
        disabled=not bool(st.session_state.engine.reporter.tts.api_key),
        help="Off by default. When enabled, the change summary is sent to ElevenLabs for MP3 synthesis.",
    )
    c1, c2, _ = st.columns([1, 1, 5])
    if c1.button("Analyze impact", type="primary", width="stretch"):
        run(st.session_state.change)
    if c2.button("Clear", width="stretch"):
        st.session_state.result = None
        st.rerun()
    if st.session_state.result:
        st.divider()
        render_result(st.session_state.result)
    else:
        st.caption("Select a scenario or describe any change that names a service in the 52-service catalog.")


if __name__ == "__main__":
    main()
