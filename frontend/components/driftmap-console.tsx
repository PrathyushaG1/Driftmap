"use client";

import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BadgeDollarSign,
  Boxes,
  BrainCircuit,
  CheckCircle2,
  ChevronRight,
  CircleDot,
  Clock3,
  Database,
  ExternalLink,
  FileText,
  GitBranch,
  History,
  LoaderCircle,
  Menu,
  Network,
  Play,
  Radio,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  SquareTerminal,
  Users,
  X,
  type LucideIcon,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { analyzeChange, getCatalog, getRun, getRuns } from "@/lib/api";
import { connectionCopy, decisionCopy, formatCost, formatCurrency, severityRank, type ConnectionStatus } from "@/lib/presentation";
import type { AnalysisResult, Catalog, RunSummary } from "@/lib/types";
import { ImpactGraph } from "./impact-graph";

const fallbackCatalog: Catalog = {
  graph: { services: 0, dependencies: 0, teams: [] },
  agents: ["Orchestrator", "Discovery", "SLA Guardian", "Compliance", "Reporter"],
  scenarios: [
    { id: "demo-1", name: "Payments API deprecation", input: "Deprecate Payments API v1" },
    { id: "demo-2", name: "EU data migration", input: "Migrate user data to EU region" },
    { id: "demo-3", name: "Admin 2FA policy", input: "Add 2FA requirement for admin accounts" },
  ],
};

const agentIcons: Record<string, LucideIcon> = {
  Orchestrator: BrainCircuit,
  Discovery: Network,
  "SLA Guardian": Clock3,
  Compliance: ShieldAlert,
  Reporter: FileText,
};

type Tab = "map" | "systems" | "risks" | "trace";

function Metric({ icon: Icon, label, value, detail, tone = "default" }: { icon: LucideIcon; label: string; value: string | number; detail: string; tone?: string }) {
  return (
    <article className={`metric-card metric-${tone}`}>
      <div className="metric-top"><span>{label}</span><Icon size={16} /></div>
      <strong>{value}</strong>
      <small>{detail}</small>
    </article>
  );
}

function AgentStatus({ name, active = false }: { name: string; active?: boolean }) {
  const Icon = agentIcons[name] ?? Activity;
  return (
    <div className={`agent-status ${active ? "agent-active" : ""}`}>
      <span className="agent-icon"><Icon size={15} /></span>
      <span>{name}</span>
      <CircleDot className="agent-dot" size={12} />
    </div>
  );
}

function EmptyWorkspace({ catalog }: { catalog: Catalog }) {
  return (
    <section className="empty-workspace">
      <div className="empty-orbit" aria-hidden="true"><Network size={32} /></div>
      <p className="eyebrow">Ready for analysis</p>
      <h2>Your change intelligence workspace</h2>
      <p>Describe a proposed change to map the technical blast radius, contractual exposure, regulatory controls, and accountable owners.</p>
      <div className="capability-grid">
        <div><Boxes size={18} /><strong>{catalog.graph.services || "—"}</strong><span>services indexed</span></div>
        <div><GitBranch size={18} /><strong>{catalog.graph.dependencies || "—"}</strong><span>dependency edges</span></div>
        <div><Users size={18} /><strong>{catalog.graph.teams.length || "—"}</strong><span>owner teams</span></div>
        <div><BrainCircuit size={18} /><strong>{catalog.agents.length}</strong><span>specialist agents</span></div>
      </div>
    </section>
  );
}

function DecisionBanner({ result }: { result: AnalysisResult }) {
  const decision = decisionCopy(result.context.decision_status);
  const Icon = decision.tone === "success" ? CheckCircle2 : AlertTriangle;
  return (
    <section className={`decision-banner tone-${decision.tone}`}>
      <span className="decision-icon"><Icon size={21} /></span>
      <div><span>Decision gate</span><h2>{decision.label}</h2><p>{decision.detail}</p></div>
      <div className="decision-meta"><span>Review</span><strong>{result.context.review_notes}</strong></div>
    </section>
  );
}

function RiskPanel({ result }: { result: AnalysisResult }) {
  return (
    <div className="risk-columns">
      <section className="risk-column">
        <header><div><p className="eyebrow">Contractual</p><h3>SLA exposure</h3></div><span className="count-badge">{result.context.sla_risks.length}</span></header>
        {result.context.sla_risks.length ? result.context.sla_risks.map((risk) => (
          <article className="risk-card" key={`${risk.service_id}-${risk.sla_type}`}>
            <div className="risk-card-title"><div><strong>{risk.service}</strong><span>{risk.current_commitment}</span></div><b>{formatCurrency(risk.penalty_exposure_usd)}</b></div>
            <div className="risk-tags"><span>{risk.risk_level.replaceAll("_", " ")}</span><span>{risk.team_owner}</span></div>
            <p>{risk.mitigation}</p>
          </article>
        )) : <div className="quiet-state"><CheckCircle2 size={18} />No SLA exposure identified.</div>}
      </section>
      <section className="risk-column">
        <header><div><p className="eyebrow">Regulatory</p><h3>Compliance controls</h3></div><span className="count-badge">{result.context.compliance_flags.length}</span></header>
        {result.context.compliance_flags.length ? result.context.compliance_flags.map((flag) => (
          <article className="risk-card" key={`${flag.framework_key}-${flag.requirement_id}`}>
            <div className="risk-card-title"><div><strong>{flag.framework_key} · {flag.requirement_id}</strong><span>{flag.requirement}</span></div>{flag.is_blocking && <b className="blocking-label">Blocking</b>}</div>
            <p>{flag.description}</p>
            <div className="reviewer-row"><Users size={14} /><span>{flag.reviewer}</span></div>
          </article>
        )) : <div className="quiet-state"><CheckCircle2 size={18} />No compliance controls triggered.</div>}
      </section>
    </div>
  );
}

function TracePanel({ result }: { result: AnalysisResult }) {
  return (
    <div className="trace-list">
      {result.agent_trace.map((step, index) => (
        <article className="trace-step" key={`${step.step}-${step.agent}`}>
          <div className="trace-index">{String(step.step).padStart(2, "0")}</div>
          <div className="trace-line" aria-hidden="true">{index < result.agent_trace.length - 1 && <span />}</div>
          <div className="trace-content"><div><strong>{step.agent}</strong><span>{step.action.replaceAll("_", " ")}</span></div><code>{step.duration_ms.toFixed(2)}ms · {formatCost(step.cost_usd)}</code></div>
        </article>
      ))}
    </div>
  );
}

function SystemsTable({ result }: { result: AnalysisResult }) {
  const systems = useMemo(() => [...result.context.affected_systems].sort((a, b) => severityRank(a.impact_severity) - severityRank(b.impact_severity)), [result]);
  return (
    <div className="table-wrap">
      <table><thead><tr><th>Service</th><th>Severity</th><th>Owner</th><th>Distance</th><th>Dependency</th><th>Path</th></tr></thead>
        <tbody>{systems.map((system) => <tr key={system.service_id}><td><strong>{system.service_name}</strong><code>{system.service_id}</code></td><td><span className={`severity severity-${system.impact_severity}`}>{system.impact_severity}</span></td><td>{system.team_owner}</td><td>{system.distance_from_change}</td><td>{system.dependency_type.replaceAll("_", " ")}</td><td><code>{system.impact_path.join(" → ")}</code></td></tr>)}</tbody>
      </table>
    </div>
  );
}

function LoadingAgency() {
  return (
    <section className="loading-agency" aria-live="polite">
      <LoaderCircle className="spin" size={22} />
      <div><strong>Agency analysis in progress</strong><span>Discovery, SLA, and compliance specialists are resolving impact in parallel.</span></div>
      <div className="loading-agents">{fallbackCatalog.agents.map((agent, index) => <span key={agent} style={{ animationDelay: `${index * 160}ms` }}>{agent}</span>)}</div>
    </section>
  );
}

export function DriftmapConsole() {
  const [catalog, setCatalog] = useState<Catalog>(fallbackCatalog);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [change, setChange] = useState("Deprecate Payments API v1");
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>("map");
  const [loading, setLoading] = useState(false);
  const [loadingRun, setLoadingRun] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>("connecting");
  const [mobileNav, setMobileNav] = useState(false);
  const historyRequest = useRef(0);

  const connect = useCallback(async () => {
    try {
      const [nextCatalog, nextRuns] = await Promise.all([getCatalog(), getRuns()]);
      setCatalog(nextCatalog);
      setRuns(nextRuns);
      setConnectionStatus("connected");
      setNotice(null);
    } catch {
      setConnectionStatus("offline");
      setNotice("The analysis API is unavailable. Retry when the backend is healthy.");
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => { void connect(); }, 0);
    return () => window.clearTimeout(timer);
  }, [connect]);

  async function analyze() {
    const description = change.trim();
    if (!description || loading) return;
    setLoading(true);
    setError(null);
    setNotice(null);
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 45_000);
    try {
      const analysis = await analyzeChange(description, controller.signal);
      setResult(analysis);
      setConnectionStatus("connected");
      setActiveTab("map");
      try { setRuns(await getRuns()); }
      catch { setNotice("Analysis completed, but run history could not be refreshed."); }
    } catch (caught) {
      setConnectionStatus("offline");
      setError(caught instanceof Error && caught.name === "AbortError" ? "Analysis timed out. The backend may be unavailable." : caught instanceof Error ? caught.message : "Analysis failed.");
    } finally {
      window.clearTimeout(timeout);
      setLoading(false);
    }
  }

  async function loadRun(runId: string) {
    const requestId = ++historyRequest.current;
    setLoadingRun(runId);
    setError(null);
    try {
      const selected = await getRun(runId);
      if (requestId !== historyRequest.current) return;
      setResult(selected);
      setMobileNav(false);
      setConnectionStatus("connected");
    }
    catch (caught) { if (requestId === historyRequest.current) setError(caught instanceof Error ? caught.message : "Could not load run."); }
    finally { if (requestId === historyRequest.current) setLoadingRun(null); }
  }

  const decision = result ? decisionCopy(result.context.decision_status) : null;
  const connection = connectionCopy(connectionStatus);

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
        <div className="brand-row"><div className="brand-mark"><GitBranch size={18} /></div><div><strong>DRIFTMAP</strong><span>Change intelligence</span></div><button className="mobile-close" onClick={() => setMobileNav(false)} aria-label="Close navigation"><X size={18} /></button></div>
        <nav className="nav-links"><button className="nav-active"><Sparkles size={16} />Analyze change</button><a href="https://github.com/PrathyushaG1/Driftmap" target="_blank" rel="noreferrer"><Database size={16} />Service catalog<ExternalLink size={12} /></a></nav>
        <div className="sidebar-section"><p>Agency</p>{catalog.agents.map((agent) => <AgentStatus key={agent} name={agent} active={loading} />)}</div>
        <div className="sidebar-section history-section"><div className="section-title"><p>Recent runs</p><History size={13} /></div><div className="run-list">{runs.length ? runs.map((run) => <button key={run.run_id} onClick={() => loadRun(run.run_id)} className={result?.run_id === run.run_id ? "run-active" : ""}><span className={`run-tone tone-${decisionCopy(run.decision_status).tone}`} /> <div><strong>{run.change_description}</strong><span>{run.affected} systems · {formatCurrency(run.penalty)}</span></div>{loadingRun === run.run_id ? <LoaderCircle className="spin" size={13} /> : <ChevronRight size={13} />}</button>) : <div className="no-runs">No completed runs yet.</div>}</div></div>
        <div className={`sidebar-footer ${connection.live ? "" : "connection-offline"}`}><Radio size={13} /><span>{connection.label}</span><code>v0.2</code></div>
      </aside>

      {mobileNav && <button className="sidebar-scrim" onClick={() => setMobileNav(false)} aria-label="Close navigation overlay" />}

      <main className="main-area">
        <header className="topbar"><button className="menu-button" onClick={() => setMobileNav(true)} aria-label="Open navigation"><Menu size={19} /></button><div><span className={`live-dot ${connection.live ? "" : "live-dot-offline"}`} />{connection.live ? "Enterprise graph live" : connection.label}</div><div className="topbar-stats">{connection.live ? <><span>{catalog.graph.services} services</span><span>{catalog.graph.dependencies} edges</span></> : <button className="retry-button" onClick={() => void connect()}><RefreshCw size={12} />Retry</button>}<a href="/api/backend/docs" target="_blank">API docs <ExternalLink size={12} /></a></div></header>

        <div className="workspace">
          <section className="hero-copy"><p className="eyebrow"><span>◈</span> Enterprise change intelligence</p><h1>Know what breaks<br />before you ship.</h1><p>Map technical dependencies, contractual exposure, compliance controls, and accountable teams from one proposed change.</p></section>

          <section className="composer-card">
            <div className="composer-heading"><div><Search size={18} /><span>Proposed change</span></div><code>{change.length}/2000</code></div>
            <textarea value={change} onChange={(event) => setChange(event.target.value.slice(0, 2000))} onKeyDown={(event) => { if ((event.metaKey || event.ctrlKey) && event.key === "Enter") void analyze(); }} placeholder="Describe an API, policy, data, workflow, or SLA change…" aria-label="Proposed change description" />
            <div className="scenario-row"><span>Try</span>{catalog.scenarios.slice(0, 4).map((scenario) => <button key={scenario.id} onClick={() => setChange(scenario.input)}>{scenario.name}</button>)}</div>
            <div className="composer-footer"><div><SquareTerminal size={14} /><span>Ctrl/⌘ + Enter to run</span></div><button className="analyze-button" onClick={() => void analyze()} disabled={loading || !change.trim()}>{loading ? <><LoaderCircle className="spin" size={16} />Analyzing</> : <>Analyze impact<ArrowRight size={16} /></>}</button></div>
          </section>

          {error && <div className="error-banner" role="alert"><AlertTriangle size={18} /><span>{error}</span><button onClick={() => setError(null)}><X size={15} /></button></div>}
          {notice && <div className="notice-banner" role="status"><AlertTriangle size={18} /><span>{notice}</span><button onClick={() => setNotice(null)}><X size={15} /></button></div>}
          {loading && <LoadingAgency />}

          {!loading && !result && <EmptyWorkspace catalog={catalog} />}

          {!loading && result && <div className="results-area">
            <DecisionBanner result={result} />
            <section className="metric-grid">
              <Metric icon={Boxes} label="Affected systems" value={result.context.total_affected} detail={`${result.context.critical_path_services.length} critical-path services`} tone="violet" />
              <Metric icon={Clock3} label="SLA risks" value={result.context.sla_risks.length} detail="contractual commitments" tone="amber" />
              <Metric icon={BadgeDollarSign} label="Penalty exposure" value={formatCurrency(result.context.total_penalty_exposure)} detail="modeled maximum" tone="danger" />
              <Metric icon={ShieldAlert} label="Compliance" value={result.context.compliance_flags.length} detail={`${result.context.compliance_flags.filter((flag) => flag.is_blocking).length} blocking ${result.context.compliance_flags.filter((flag) => flag.is_blocking).length === 1 ? "control" : "controls"}`} tone="blue" />
              <Metric icon={Activity} label="Agency run" value={`${result.cost_summary.total_duration_seconds.toFixed(2)}s`} detail={`${formatCost(result.cost_summary.total_cost_usd)} estimated`} tone="green" />
            </section>

            <section className="result-panel">
              <div className="tabbar" role="tablist">{([ ["map", Network, "Blast radius"], ["systems", Boxes, "Systems"], ["risks", ShieldAlert, "Risk controls"], ["trace", Activity, "Agent trace"] ] as Array<[Tab, LucideIcon, string]>).map(([tab, Icon, label]) => <button key={tab} role="tab" aria-selected={activeTab === tab} className={activeTab === tab ? "tab-active" : ""} onClick={() => setActiveTab(tab)}><Icon size={15} />{label}</button>)}</div>
              <div className="panel-body">
                {activeTab === "map" && <div className="map-layout"><div><div className="panel-heading"><div><p className="eyebrow">Dependency graph</p><h3>Change blast radius</h3></div><span className={`decision-pill tone-${decision?.tone}`}>{decision?.label}</span></div><ImpactGraph result={result} /></div><aside className="briefing-card"><div className="briefing-title"><Play size={16} /><div><span>Executive briefing</span><small>{result.reports.voice_status.replaceAll("_", " ")}</small></div></div><p>{result.reports.spoken_report}</p><div className="briefing-footer"><code>{result.run_id}</code><span>{result.change_type.replaceAll("_", " ")}</span></div></aside></div>}
                {activeTab === "systems" && <SystemsTable result={result} />}
                {activeTab === "risks" && <RiskPanel result={result} />}
                {activeTab === "trace" && <TracePanel result={result} />}
              </div>
            </section>
          </div>}
        </div>
      </main>
    </div>
  );
}
