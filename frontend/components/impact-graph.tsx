"use client";

import { Background, BackgroundVariant, Controls, MiniMap, ReactFlow, type Edge, type Node } from "@xyflow/react";
import { useMemo } from "react";
import type { AnalysisResult } from "@/lib/types";

const severityColor: Record<string, string> = {
  critical: "#ff6b7a",
  high: "#f2b84b",
  medium: "#8b8cff",
  low: "#43d17a",
};

function humanize(id: string): string {
  return id.split("-").map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(" ");
}

function graphElements(result: AnalysisResult): { nodes: Node[]; edges: Edge[] } {
  const systems = result.context.affected_systems;
  const targetId = systems[0]?.impact_path[0] ?? "proposed-change";
  const byDistance = new Map<number, typeof systems>();
  for (const system of systems) {
    const group = byDistance.get(system.distance_from_change) ?? [];
    group.push(system);
    byDistance.set(system.distance_from_change, group);
  }

  const nodes: Node[] = [{
    id: targetId,
    position: { x: 24, y: Math.max(120, systems.length * 20) },
    data: { label: humanize(targetId) },
    style: {
      background: "#23243d",
      border: "1px solid #8b8cff",
      color: "#f7f8f8",
      borderRadius: 12,
      padding: 12,
      width: 176,
      fontWeight: 600,
      boxShadow: "0 0 28px rgba(113,112,255,.2)",
    },
  }];

  for (const [distance, group] of byDistance) {
    group.forEach((system, index) => {
      nodes.push({
        id: system.service_id,
        position: { x: 260 + (distance - 1) * 236, y: 24 + index * 86 },
        data: { label: system.service_name },
        style: {
          background: "#151820",
          border: `1px solid ${severityColor[system.impact_severity] ?? "#2a2f3a"}`,
          color: "#d9dce3",
          borderRadius: 10,
          padding: 10,
          width: 188,
          fontSize: 12,
        },
      });
    });
  }

  const known = new Set(nodes.map((node) => node.id));
  const seen = new Set<string>();
  const edges: Edge[] = [];
  for (const system of systems) {
    const path = system.impact_path;
    for (let index = 0; index < path.length - 1; index += 1) {
      const source = path[index];
      const target = path[index + 1];
      const id = `${source}->${target}`;
      if (!known.has(source) || !known.has(target) || seen.has(id)) continue;
      seen.add(id);
      edges.push({ id, source, target, animated: system.impact_severity === "critical", style: { stroke: "#555d70", strokeWidth: 1.4 } });
    }
  }
  return { nodes, edges };
}

export function ImpactGraph({ result }: { result: AnalysisResult }) {
  const { nodes, edges } = useMemo(() => graphElements(result), [result]);
  return (
    <div className="impact-graph" aria-label="Affected service dependency map">
      <ReactFlow nodes={nodes} edges={edges} fitView fitViewOptions={{ padding: 0.22 }} nodesDraggable={false} nodesConnectable={false} minZoom={0.45} maxZoom={1.35}>
        <Background variant={BackgroundVariant.Dots} gap={22} size={1} color="#262c37" />
        <MiniMap pannable zoomable nodeColor={(node) => String(node.style?.borderColor ?? "#7170ff")} maskColor="rgba(8,9,11,.78)" />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
