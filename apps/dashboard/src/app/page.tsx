"use client";
import { Suspense } from "react";
import { Navbar } from "@/components/Navbar";
import { WsProvider } from "@/components/WsProvider";
import { PortfolioPanel } from "@/components/panels/PortfolioPanel";
import { AgentPanel } from "@/components/panels/AgentPanel";
import { NewsPanel } from "@/components/panels/NewsPanel";
import { SimulationPanel } from "@/components/panels/SimulationPanel";
import { SwarmGraph } from "@/components/swarm/SwarmGraph";
import { PriceChart } from "@/components/charts/PriceChart";
import { useSwarmStore } from "@/store/swarm";
import { api } from "@/lib/api";

function TriggerAnalysisButton() {
  const { activeSymbol, setIsAnalyzing } = useSwarmStore();

  const handleAnalyze = async () => {
    setIsAnalyzing(true);
    await api.triggerAnalysis(activeSymbol);
  };

  return (
    <button
      onClick={handleAnalyze}
      className="px-4 py-2 text-xs font-mono font-bold text-terminal-bg bg-brand-cyan rounded hover:bg-brand-cyanDim transition-colors"
    >
      ▶ RUN SWARM ANALYSIS
    </button>
  );
}

function RiskBanner() {
  return (
    <div className="flex items-center gap-2 px-4 py-2 bg-terminal-elevated border border-terminal-border rounded text-xs font-mono text-text-muted">
      <span className="text-brand-yellow">⚠</span>
      <span>
        PAPER TRADING ONLY — No real funds. All signals are probabilistic estimates for research purposes only. NOT financial advice.
      </span>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <WsProvider>
      <div className="min-h-screen flex flex-col">
        <Navbar />

        <main className="flex-1 p-4 md:p-6 space-y-6 max-w-[1920px] mx-auto w-full">
          {/* Risk disclaimer */}
          <RiskBanner />

          {/* Portfolio Overview */}
          <Suspense fallback={<div className="h-24 panel animate-pulse" />}>
            <PortfolioPanel />
          </Suspense>

          {/* Main grid */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left: Chart + Simulation */}
            <div className="lg:col-span-2 space-y-6">
              <Suspense fallback={<div className="h-80 panel animate-pulse" />}>
                <PriceChart />
              </Suspense>

              <Suspense fallback={<div className="h-64 panel animate-pulse" />}>
                <SimulationPanel />
              </Suspense>

              <Suspense fallback={<div className="h-48 panel animate-pulse" />}>
                <SwarmGraph />
              </Suspense>
            </div>

            {/* Right: Agents + News */}
            <div className="space-y-6">
              <div className="flex justify-end">
                <TriggerAnalysisButton />
              </div>

              <Suspense fallback={<div className="h-96 panel animate-pulse" />}>
                <AgentPanel />
              </Suspense>

              <Suspense fallback={<div className="h-64 panel animate-pulse" />}>
                <NewsPanel />
              </Suspense>
            </div>
          </div>
        </main>

        {/* Footer */}
        <footer className="border-t border-terminal-border px-6 py-3 flex items-center justify-between">
          <span className="text-xs font-mono text-text-muted">
            SWARM TERMINAL v1.0 — AI Market Intelligence Platform
          </span>
          <span className="text-xs font-mono text-text-muted">
            PAPER TRADING — EDUCATIONAL ONLY
          </span>
        </footer>
      </div>
    </WsProvider>
  );
}
