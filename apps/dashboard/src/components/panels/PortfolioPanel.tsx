"use client";
import { useEffect } from "react";
import { useSwarmStore } from "@/store/swarm";
import { MetricCard } from "@/components/ui/MetricCard";
import { formatCurrency, formatPct } from "@/lib/utils";
import { api } from "@/lib/api";
import type { PortfolioStats } from "@/types";

export function PortfolioPanel() {
  const { portfolio, setPortfolio } = useSwarmStore();

  useEffect(() => {
    const load = async () => {
      const data = await api.getPortfolio();
      setPortfolio(data as PortfolioStats);
    };
    load();
    const interval = setInterval(load, 10_000);
    return () => clearInterval(interval);
  }, [setPortfolio]);

  const p = portfolio;

  return (
    <div className="space-y-3">
      <h2 className="text-xs font-mono text-text-secondary tracking-widest uppercase flex items-center gap-2">
        <span className="w-1.5 h-1.5 rounded-full bg-brand-green animate-pulse-slow" />
        PORTFOLIO OVERVIEW
      </h2>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <MetricCard
          label="Portfolio Value"
          value={p ? formatCurrency(p.portfolio_value) : "—"}
          subValue="Paper Trading"
          glowColor="cyan"
        />
        <MetricCard
          label="Total PnL"
          value={p ? formatCurrency(p.total_pnl) : "—"}
          subValue={p ? formatPct(p.total_pnl_pct) : undefined}
          trend={p ? (p.total_pnl >= 0 ? "up" : "down") : "neutral"}
          glowColor={p ? (p.total_pnl >= 0 ? "green" : "red") : "none"}
        />
        <MetricCard
          label="Daily PnL"
          value={p ? formatCurrency(p.daily_pnl) : "—"}
          trend={p ? (p.daily_pnl >= 0 ? "up" : "down") : "neutral"}
        />
        <MetricCard
          label="Win Rate"
          value={p ? `${(p.win_rate * 100).toFixed(1)}%` : "—"}
          subValue={p ? `${p.total_trades} trades` : undefined}
        />
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <MetricCard
          label="Max Drawdown"
          value={p ? formatPct(p.drawdown_pct) : "—"}
          trend={p ? (p.drawdown_pct < -5 ? "down" : "neutral") : "neutral"}
        />
        <MetricCard
          label="Sharpe Ratio"
          value={p ? p.sharpe_ratio.toFixed(2) : "—"}
        />
        <MetricCard
          label="Open Positions"
          value={p ? p.open_positions.toString() : "—"}
        />
        <MetricCard
          label="Cash Balance"
          value={p ? formatCurrency(p.cash_balance) : "—"}
          subValue={
            p
              ? `${((p.cash_balance / p.portfolio_value) * 100).toFixed(0)}% liquid`
              : undefined
          }
        />
      </div>
    </div>
  );
}
