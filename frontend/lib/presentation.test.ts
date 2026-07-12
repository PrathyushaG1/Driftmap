import { describe, expect, it } from "vitest";
import { connectionCopy, decisionCopy, formatCost, formatCurrency, severityRank } from "./presentation";

describe("presentation contract", () => {
  it("formats enterprise exposure consistently", () => {
    expect(formatCurrency(15000)).toBe("$15,000");
    expect(formatCurrency(0)).toBe("$0");
    expect(formatCost(0.106)).toBe("$0.106");
  });

  it("maps fail-closed decisions to explicit UI language", () => {
    expect(decisionCopy("manual_validation_required")).toEqual({
      label: "Manual validation required",
      tone: "danger",
      detail: "No catalog match. Do not proceed until a service owner validates scope.",
    });
    expect(decisionCopy("blocked").tone).toBe("danger");
    expect(decisionCopy("approval_required").tone).toBe("warning");
    expect(decisionCopy("standard_review").tone).toBe("success");
  });

  it("orders blast-radius severity from most to least urgent", () => {
    expect(["low", "critical", "medium", "high"].sort((a, b) => severityRank(a) - severityRank(b))).toEqual([
      "critical",
      "high",
      "medium",
      "low",
    ]);
  });

  it("never labels an unavailable backend as connected", () => {
    expect(connectionCopy("connecting")).toEqual({ label: "Connecting to API", live: false });
    expect(connectionCopy("offline")).toEqual({ label: "API unavailable", live: false });
    expect(connectionCopy("connected")).toEqual({ label: "API connected", live: true });
  });
});
