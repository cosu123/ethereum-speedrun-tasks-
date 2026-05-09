"use client";
import { useSwarmStore } from "@/store/swarm";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { cn } from "@/lib/utils";
import type { SimulationScenario } from "@/types";

const SCENARIO_COLORS: Record<string, string> = {
  "Bull Scenario": "#00FF88",
  "Breakout": "#00D4FF",
  "Base Case": "#8B5CF6",
  "Consolidation": "#FFD700",
  "Bear Scenario": "#FF8C00",
  "Tail Risk": "#FF4444",
};

const ACTION_COLORS: Record<string, string> = {
  BUY: "text-signal-buy",
  SELL: "text-signal-sell",
  HOLD: "text-signal-hold",
  WAIT: "text-signal-wait",
};

function ScenarioBar({ scenario }: { scenario: SimulationScenario }) {
  const color = SCENARIO_COLORS[scenario.name] || "#8B5CF6";
  const actionColor = ACTION_COLORS[scenario.action] || "text-text-secondary";
  const isPositive = scenario.expected_return_pct >= 0;

  return (
    <div className="panel-elevated p-3 space-y-2">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
          <span className="text-xs font-mono text-text-primary">{scenario.name}</span>
        </div>
        <div className="flex items-center gap-3">
          <span className={cn("text-xs font-mono font-bold", isPositive ? "text-brand-green" : "text-brand-red")}>
            {isPositive ? "+" : ""}{scenario.expected_return_pct.toFixed(2)}%
          </span>
          <span className={cn("text-xs font-mono font-bold", actionColor)}>
            {scenario.action}
          </span>
        </div>
      </div>

      <div className="space-y-1">
        <div className="flex justify-between text-xs text-text-muted font-mono">
          <span>Probability</span>
          <span>{(scenario.probability * 100).toFixed(0)}%</span>
        </div>
        <div className="h-1.5 w-full bg-terminal-border rounded-full">
          <div
            className="h-full rounded-full transition-all duration-500"
            style={{
              width: `${scenario.probability * 100}%`,
              backgroundColor: color,
            }}
          />
        </div>
      </div>

      <p className="text-xs text-text-muted">{scenario.description}</p>
    </div>
  );
}

export function SimulationPanel() {
  const { simulation } = useSwarmStore();

  if (!simulation) {
    return (
      <div className="space-y-3">
        <h2 className="text-xs font-mono text-text-secondary tracking-widest uppercase flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-brand-purple animate-pulse-slow" />
          MONTE CARLO SIMULATION
        </h2>
        <div className="panel p-6 text-center text-text-muted text-sm font-mono">
          Simulation data loading...
        </div>
      </div>
    );
  }

  const chartData = simulation.scenarios.map((s) => ({
    name: s.name.replace(" Scenario", "").replace(" Case", ""),
    probability: (s.probability * 100).toFixed(0),
    return: s.expected_return_pct.toFixed(2),
    fill: SCENARIO_COLORS[s.name] || "#8B5CF6",
  }));

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-xs font-mono text-text-secondary tracking-widest uppercase flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-brand-purple animate-pulse-slow" />
          MONTE CARLO — {simulation.asset_symbol}
        </h2>
        <span className="text-xs font-mono text-text-muted">
          {simulation.horizon_hours}h horizon
        </span>
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-2">
        <div className="panel p-2 text-center">
          <div className="text-xs text-text-muted font-mono">PROB UP</div>
          <div className="text-lg font-mono font-bold text-brand-green">
            {(simulation.probability_positive * 100).toFixed(1)}%
          </div>
        </div>
        <div className="panel p-2 text-center">
          <div className="text-xs text-text-muted font-mono">MEAN RETURN</div>
          <div className={cn(
            "text-lg font-mono font-bold",
            simulation.mean_return_pct >= 0 ? "text-brand-green" : "text-brand-red"
          )}>
            {simulation.mean_return_pct >= 0 ? "+" : ""}{simulation.mean_return_pct.toFixed(2)}%
          </div>
        </div>
        <div className="panel p-2 text-center">
          <div className="text-xs text-text-muted font-mono">VAR 95%</div>
          <div className="text-lg font-mono font-bold text-brand-red">
            {simulation.var_95_pct.toFixed(2)}%
          </div>
        </div>
      </div>

      {/* Scenarios */}
      <div className="space-y-2">
        {simulation.scenarios.map((s) => (
          <ScenarioBar key={s.name} scenario={s} />
        ))}
      </div>
    </div>
  );
}
