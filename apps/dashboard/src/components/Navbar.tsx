"use client";
import { useSwarmStore } from "@/store/swarm";
import { SignalBadge } from "@/components/ui/SignalBadge";
import { cn } from "@/lib/utils";
import type { SignalType } from "@/types";

const SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"];

export function Navbar() {
  const { wsConnected, lastUpdate, activeSymbol, setActiveSymbol, consensus, isAnalyzing } =
    useSwarmStore();

  return (
    <header className="sticky top-0 z-50 border-b border-terminal-border bg-terminal-surface/80 backdrop-blur-sm">
      <div className="flex items-center justify-between px-6 h-14">
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div className="flex flex-col">
            <span className="text-sm font-mono font-bold text-brand-cyan tracking-widest">
              SWARM
            </span>
            <span className="text-xs font-mono text-text-muted tracking-[0.3em] -mt-1">
              TERMINAL
            </span>
          </div>
          <div className="h-6 w-px bg-terminal-border" />
          <span className="text-xs font-mono text-text-muted">
            AI MARKET INTELLIGENCE v1.0
          </span>
        </div>

        {/* Symbol selector */}
        <div className="flex items-center gap-1">
          {SYMBOLS.map((s) => (
            <button
              key={s}
              onClick={() => setActiveSymbol(s)}
              className={cn(
                "px-3 py-1.5 text-xs font-mono rounded transition-all",
                activeSymbol === s
                  ? "bg-brand-cyan/10 text-brand-cyan border border-brand-cyan/30"
                  : "text-text-secondary hover:text-text-primary hover:bg-terminal-elevated"
              )}
            >
              {s.replace("USDT", "")}
            </button>
          ))}
        </div>

        {/* Status */}
        <div className="flex items-center gap-4">
          {isAnalyzing && (
            <span className="text-xs font-mono text-brand-cyan animate-pulse">
              ◌ SWARM ANALYZING
            </span>
          )}
          {consensus && (
            <SignalBadge signal={consensus.signal as SignalType} size="sm" />
          )}
          <div className="flex items-center gap-1.5">
            <div
              className={cn(
                "w-2 h-2 rounded-full",
                wsConnected
                  ? "bg-brand-green animate-pulse-slow"
                  : "bg-brand-red animate-pulse"
              )}
            />
            <span className="text-xs font-mono text-text-muted">
              {wsConnected ? "LIVE" : "OFFLINE"}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
