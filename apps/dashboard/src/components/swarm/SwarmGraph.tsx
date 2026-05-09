"use client";
import { useMemo, useCallback } from "react";
import ReactFlow, {
  Node,
  Edge,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  BackgroundVariant,
  MarkerType,
} from "reactflow";
import "reactflow/dist/style.css";
import { useSwarmStore } from "@/store/swarm";
import type { AgentOutput, SignalType } from "@/types";

const SIGNAL_COLORS: Record<SignalType | string, string> = {
  BUY: "#00FF88",
  SELL: "#FF4444",
  HOLD: "#FFD700",
  WAIT: "#8B5CF6",
};

const AGENT_POSITIONS: Record<string, { x: number; y: number }> = {
  TechnicalAnalysisAgent: { x: 0, y: 0 },
  OrderFlowAgent: { x: 250, y: 0 },
  PolymarketAgent: { x: 500, y: 0 },
  SentimentAgent: { x: 0, y: 180 },
  NewsAgent: { x: 250, y: 180 },
  VolatilityAgent: { x: 500, y: 180 },
  RiskAgent: { x: 125, y: 360 },
  SupervisorAgent: { x: 375, y: 360 },
};

const AGENT_LABELS: Record<string, string> = {
  TechnicalAnalysisAgent: "Technical",
  OrderFlowAgent: "Order Flow",
  PolymarketAgent: "Polymarket",
  SentimentAgent: "Sentiment",
  NewsAgent: "News",
  VolatilityAgent: "Volatility",
  RiskAgent: "Risk",
  SupervisorAgent: "⚡ Supervisor",
};

function buildNodes(outputs: AgentOutput[]): Node[] {
  if (outputs.length === 0) {
    return Object.entries(AGENT_POSITIONS).map(([name, pos]) => ({
      id: name,
      position: pos,
      data: { label: AGENT_LABELS[name] || name, signal: "WAIT" as SignalType, confidence: 0 },
      type: "agentNode",
    }));
  }

  return outputs.map((o) => ({
    id: o.agent,
    position: AGENT_POSITIONS[o.agent] || { x: 0, y: 0 },
    data: {
      label: AGENT_LABELS[o.agent] || o.agent,
      signal: o.signal,
      confidence: o.confidence,
    },
    type: "agentNode",
  }));
}

function buildEdges(outputs: AgentOutput[]): Edge[] {
  const edges: Edge[] = [];
  if (outputs.length === 0) return edges;

  const supervisor = outputs.find((o) => o.agent === "SupervisorAgent");

  outputs.forEach((o) => {
    if (o.agent === "SupervisorAgent") return;
    const color = SIGNAL_COLORS[o.signal] || "#484F58";
    edges.push({
      id: `${o.agent}-SupervisorAgent`,
      source: o.agent,
      target: "SupervisorAgent",
      animated: o.confidence > 0.6,
      style: { stroke: color, strokeWidth: Math.max(1, o.confidence * 3) },
      markerEnd: { type: MarkerType.ArrowClosed, color },
    });
  });

  return edges;
}

function AgentNode({ data }: { data: { label: string; signal: SignalType; confidence: number } }) {
  const color = SIGNAL_COLORS[data.signal] || "#484F58";
  const isSuper = data.label.includes("Supervisor");

  return (
    <div
      style={{
        border: `1.5px solid ${color}`,
        boxShadow: `0 0 ${data.confidence * 15}px ${color}30`,
        background: "#0D1117",
        borderRadius: 6,
        padding: "8px 14px",
        minWidth: 110,
        textAlign: "center",
      }}
    >
      <div style={{ color: "#8B949E", fontSize: 9, fontFamily: "monospace", letterSpacing: 1, marginBottom: 2 }}>
        {isSuper ? "🔮 SUPERVISOR" : "AGENT"}
      </div>
      <div style={{ color: "#E6EDF3", fontSize: 11, fontFamily: "monospace", fontWeight: 600, marginBottom: 4 }}>
        {data.label}
      </div>
      <div
        style={{
          color,
          fontSize: 10,
          fontFamily: "monospace",
          fontWeight: 700,
          letterSpacing: 2,
        }}
      >
        {data.signal}
      </div>
      <div style={{ marginTop: 4, height: 2, background: "#21262D", borderRadius: 1 }}>
        <div
          style={{
            height: "100%",
            width: `${data.confidence * 100}%`,
            background: color,
            borderRadius: 1,
            transition: "width 0.5s ease",
          }}
        />
      </div>
    </div>
  );
}

const nodeTypes = { agentNode: AgentNode };

export function SwarmGraph() {
  const { agentOutputs } = useSwarmStore();

  const initialNodes = useMemo(() => buildNodes(agentOutputs), [agentOutputs]);
  const initialEdges = useMemo(() => buildEdges(agentOutputs), [agentOutputs]);

  const [nodes, , onNodesChange] = useNodesState(initialNodes);
  const [edges, , onEdgesChange] = useEdgesState(initialEdges);

  return (
    <div className="space-y-3">
      <h2 className="text-xs font-mono text-text-secondary tracking-widest uppercase flex items-center gap-2">
        <span className="w-1.5 h-1.5 rounded-full bg-brand-cyan animate-pulse-slow" />
        SWARM INTELLIGENCE GRAPH
      </h2>

      <div className="panel h-[480px] overflow-hidden">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes}
          fitView
          proOptions={{ hideAttribution: true }}
          style={{ background: "#080B11" }}
        >
          <Background
            variant={BackgroundVariant.Dots}
            gap={24}
            size={1}
            color="#21262D"
          />
          <MiniMap
            style={{ background: "#0D1117", border: "1px solid #21262D" }}
            nodeColor={(n) =>
              SIGNAL_COLORS[(n.data as { signal: string }).signal] || "#484F58"
            }
          />
        </ReactFlow>
      </div>
    </div>
  );
}
