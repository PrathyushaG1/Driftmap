export interface Catalog {
  graph: { services: number; dependencies: number; teams: string[] };
  agents: string[];
  scenarios: Array<{ id: string; name: string; input: string }>;
}

export interface AffectedSystem {
  service_id: string;
  service_name: string;
  distance_from_change: number;
  impact_path: string[];
  dependency_type: string;
  criticality: string;
  team_owner: string;
  tier: string;
  impact_severity: string;
  compliance_tags: string[];
}

export interface SlaRisk {
  service: string;
  service_id: string;
  sla_type: string;
  current_commitment: string;
  risk_level: string;
  penalty_exposure_usd: number;
  mitigation: string;
  team_owner: string;
}

export interface ComplianceFlag {
  framework: string;
  framework_key: string;
  requirement_id: string;
  requirement: string;
  description: string;
  risk_level: string;
  affected_systems: string[];
  required_actions: string[];
  reviewer: string;
  is_blocking: boolean;
}

export interface AgentTraceStep {
  step: number;
  agent: string;
  action: string;
  duration_ms: number;
  cost_usd: number;
  output: unknown;
}

export interface AnalysisResult {
  status: "success";
  run_id: string;
  change_description: string;
  change_type: string;
  context: {
    total_affected: number;
    affected_systems: AffectedSystem[];
    critical_path_services: string[];
    sla_risks: SlaRisk[];
    total_penalty_exposure: number;
    requires_approval_from: string[];
    compliance_flags: ComplianceFlag[];
    decision_status: string;
    review_notes: string;
    completed_at: string;
  };
  reports: {
    written_report: string;
    spoken_report: string;
    audio_path: string | null;
    voice_status: string;
  };
  cost_summary: {
    total_duration_seconds: number;
    total_cost_usd: number;
    total_tokens: number;
    on_target: boolean;
  };
  agent_trace: AgentTraceStep[];
}

export interface RunSummary {
  run_id: string;
  change_description: string;
  change_type: string;
  completed_at: string;
  affected: number;
  sla_risks: number;
  penalty: number;
  compliance_flags: number;
  decision_status: string;
}
