export type DecisionStatus =
  | "manual_validation_required"
  | "blocked"
  | "approval_required"
  | "standard_review"
  | string;

export type Tone = "danger" | "warning" | "success" | "neutral";
export type ConnectionStatus = "connecting" | "connected" | "offline";

export function connectionCopy(status: ConnectionStatus): { label: string; live: boolean } {
  if (status === "connected") return { label: "API connected", live: true };
  if (status === "offline") return { label: "API unavailable", live: false };
  return { label: "Connecting to API", live: false };
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatCost(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
  }).format(value);
}

export function severityRank(severity: string): number {
  return ({ critical: 0, high: 1, medium: 2, low: 3 } as Record<string, number>)[severity] ?? 4;
}

export function decisionCopy(status: DecisionStatus): { label: string; tone: Tone; detail: string } {
  const copy: Record<string, { label: string; tone: Tone; detail: string }> = {
    manual_validation_required: {
      label: "Manual validation required",
      tone: "danger",
      detail: "No catalog match. Do not proceed until a service owner validates scope.",
    },
    blocked: {
      label: "Change blocked",
      tone: "danger",
      detail: "Blocking compliance controls must be resolved before deployment.",
    },
    approval_required: {
      label: "Approval required",
      tone: "warning",
      detail: "Contractual exposure requires accountable owner approval.",
    },
    standard_review: {
      label: "Standard review",
      tone: "success",
      detail: "No blocking controls detected. Continue through normal change governance.",
    },
  };
  return copy[status] ?? { label: "Review required", tone: "neutral", detail: "Review the analysis before proceeding." };
}
