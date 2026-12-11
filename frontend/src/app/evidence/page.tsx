
"use client";

import { useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  type Node,
  type Edge,
} from "@xyflow/react";

import "@xyflow/react/dist/style.css";
import { useWorkspace } from "@/stores/workspace";

export default function EvidencePage() {
  const { results, analyzeAll, connected, analyzing } = useWorkspace();
  const [selected, setSelected] = useState("");
  const [detail, setDetail] = useState("");

  const ids = Object.keys(results);
  const id = ids.includes(selected) ? selected : ids[0];
  const result = results[id];
  const evidence = result?.evidence_store?.evidences ?? [];
  const signals = result?.fraud_trace ?? [];

  const nodes: Node[] = [
    ...evidence.map((item, i) => ({
      id: item.evidence_id,
      position: { x: (i % 5) * 240, y: Math.floor(i / 5) * 120 },
      data: { label: `${item.source_type.toUpperCase()}: ${item.claim.slice(0, 65)}` },
      style: {
        background: "#171927",
        color: "#c7d2fe",
        border: "1px solid #45466a",
        borderRadius: 10,
        width: 210,
        fontSize: 11,
      },
    })),
  ];

  const y = Math.ceil(evidence.length / 5) * 120 + 70;

  nodes.push({
    id: "store",
    position: { x: 480, y },
    data: { label: "Validated EvidenceStore" },
    style: { background: "#37306b", color: "white", width: 210 },
  });

  const edges: Edge[] = evidence.map((item) => ({
    id: `${item.evidence_id}-store`,
    source: item.evidence_id,
    target: "store",
    style: { stroke: "#818cf8" },
  }));

  signals.forEach((signal, i) => {
    const signalId = `signal-${i}`;

    nodes.push({
      id: signalId,
      position: { x: i * 250 + 300, y: y + 150 },
      data: { label: `${signal.code} (+${signal.weight})` },
      style: { background: "#381b28", color: "#fecdd3", width: 220 },
    });

    signal.evidence_ids.forEach((ref) => {
      if (evidence.some((item) => item.evidence_id === ref)) {
        edges.push({
          id: `${ref}-${signalId}`,
          source: ref,
          target: signalId,
          animated: true,
          style: { stroke: "#fb7185" },
        });
      }
    });

    edges.push({
      id: `${signalId}-decision`,
      source: signalId,
      target: "decision",
      animated: true,
    });
  });

  nodes.push({
    id: "decision",
    position: { x: 480, y: y + 310 },
    data: {
      label: result?.decision?.route.replaceAll("_", " ") ?? "No valid decision",
    },
    style: {
      background: "#25263c",
      color: "#ffffff",
      border: "1px solid #818cf8",
      width: 210,
    },
  });

  edges.push({
    id: "store-decision",
    source: "store",
    target: "decision",
    animated: true,
    style: { stroke: "#818cf8" },
  });

  return (
    <div className="space-y-5">
      <h1 className="text-3xl font-bold">Evidence Intelligence Graph</h1>
      <p className="text-sm text-zinc-400">
        Explore the relationships between evidence, risk signals and decisions.
      </p>

      <div className="flex flex-wrap gap-3">
        <select
          value={id ?? ""}
          onChange={(e) => {
            setSelected(e.target.value);
            setDetail("");
          }}
          className="rounded-lg border bg-card p-3 text-sm"
        >
          {!ids.length && <option value="">No analyzed claims</option>}
          {ids.map((claimId) => (
            <option key={claimId}>{claimId}</option>
          ))}
        </select>

        <button
          disabled={!connected || analyzing}
          onClick={() => void analyzeAll()}
          className="rounded-lg bg-indigo-400 px-4 text-sm font-bold text-black disabled:opacity-40"
        >
          Analyze portfolio
        </button>
      </div>

      {result && (
        <div className="glass-panel h-[650px] overflow-hidden rounded-xl">
          <ReactFlow
            key={id}
            nodes={nodes}
            edges={edges}
            fitView
            className="dark"
            nodesDraggable={false}
            onNodeClick={(_, node) => {
              const item = evidence.find((e) => e.evidence_id === node.id);
              setDetail(item ? JSON.stringify(item, null, 2)
                : String(node.data.label));
            }}
          >
            <Background gap={22} color="#303140" />
            <Controls />
            <MiniMap nodeColor="#818cf8" />
          </ReactFlow>
        </div>
      )}

      {detail && (
        <pre className="glass-panel overflow-auto rounded-xl p-5 text-xs">
          {detail}
        </pre>
      )}
    </div>
  );
}
