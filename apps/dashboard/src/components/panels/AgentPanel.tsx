"use client";
import { useSwarmStore } from "@/store/swarm";
import { SignalBadge } from "@/components/ui/SignalBadge";
import { ConfidenceBar } from "@/components/ui/ConfidenceBar";
import { getRiskColor, cn } from "@/lib/utils";
import { motion, AnimatePresence } from "framer-motion";
import type { AgentOutput, SignalType } from "@/types";

const AGENT_ICONS: Record<string, string> = {
  TechnicalAnalysisAgent: "📊",
  OrderFlowAgent: "🌊",
  SentimentAgent: "🧠",
  NewsAgent: "📡",
  VolatilityAgent: "⚡",
  PolymarketAgent: "🎯",
  RiskAgent: "🛡️",
  SupervisorAgent: "🔮",
};

function AgentCard({ agent }: { agent: AgentOutput }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="panel-elevated p-3 space-y-2"
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-base">{AGENT_ICONS[agent.agent] || "🤖"}</span>
          <span className="text-xs font-mono text-text-secondary">
            {agent.agent.replace("Agent", "")}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className={cn("text-xs font-mono", getRiskColor(agent.risk_level))}>
            {agent.risk_level}
          </span>
          <SignalBadge signal={agent.signal as SignalType} size="sm" />
        </div>
      </div>

      <ConfidenceBar confidence={agent.confidence} />

      <p className="text-xs text-text-secondary leading-relaxed line-clamp-2">
        {agent.reasoning}
      </p>
    </motion.div>
  );
}

export function AgentPanel() {
  const { agentOutputs, consensus, isAnalyzing, activeSymbol } = useSwarmStore();

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-xs font-mono text-text-secondary tracking-widest uppercase flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-brand-cyan animate-pulse-slow" />
          SWARM AGENTS — {activeSymbol}
        </h2>
        {isAnalyzing && (
          <span className="text-xs font-mono text-brand-cyan animate-pulse">
            ◌ ANALYZING...
          </span>
        )}
      </div>

      {/* Consensus */}
      {consensus && (
        <div className="panel border-glow-cyan p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span>🔮</span>
              <span className="text-sm font-mono font-semibold text-brand-cyan">
                SWARM CONSENSUS
              </span>
            </div>
            <SignalBadge signal={consensus.signal} size="lg" />
          </div>

          <ConfidenceBar confidence={consensus.confidence} />

          <p className="text-xs text-text-secondary leading-relaxed">
            {consensus.explanation?.slice(0, 300)}
          </p>

          {consensus.recommended_size_pct && (
            <div className="grid grid-cols-3 gap-3 pt-1">
              <div className="text-center">
                <div className="text-xs text-text-muted font-mono">SIZE</div>
                <div className="text-sm font-mono text-brand-cyan">
                  {(consensus.recommended_size_pct * 100).toFixed(1)}%
                </div>
              </div>
              <div className="text-center">
                <div className="text-xs text-text-muted font-mono">STOP</div>
                <div className="text-sm font-mono text-brand-red">
                  -{((consensus.stop_loss_pct || 0) * 100).toFixed(2)}%
                </div>
              </div>
              <div className="text-center">
                <div className="text-xs text-text-muted font-mono">TARGET</div>
                <div className="text-sm font-mono text-brand-green">
                  +{((consensus.take_profit_pct || 0) * 100).toFixed(2)}%
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Individual agents */}
      <div className="space-y-2">
        <AnimatePresence mode="popLayout">
          {agentOutputs.length > 0 ? (
            agentOutputs.map((agent) => (
              <AgentCard key={agent.agent} agent={agent} />
            ))
          ) : (
            <div className="panel p-6 text-center text-text-muted text-sm font-mono">
              Awaiting swarm analysis...
            </div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
