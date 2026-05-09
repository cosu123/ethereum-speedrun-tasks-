import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(value: number, decimals = 2): string {
  if (Math.abs(value) >= 1_000_000) {
    return `$${(value / 1_000_000).toFixed(2)}M`;
  }
  if (Math.abs(value) >= 1_000) {
    return `$${(value / 1_000).toFixed(2)}K`;
  }
  return `$${value.toFixed(decimals)}`;
}

export function formatPct(value: number, decimals = 2): string {
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(decimals)}%`;
}

export function formatPrice(value: number): string {
  if (value >= 10_000) return value.toLocaleString("en-US", { maximumFractionDigits: 0 });
  if (value >= 100) return value.toFixed(2);
  if (value >= 1) return value.toFixed(4);
  return value.toFixed(6);
}

export function getSignalColor(signal: string): string {
  switch (signal) {
    case "BUY": return "text-signal-buy";
    case "SELL": return "text-signal-sell";
    case "HOLD": return "text-signal-hold";
    case "WAIT": return "text-signal-wait";
    default: return "text-text-secondary";
  }
}

export function getSignalBg(signal: string): string {
  switch (signal) {
    case "BUY": return "bg-signal-buy/10 border-signal-buy/30 text-signal-buy";
    case "SELL": return "bg-signal-sell/10 border-signal-sell/30 text-signal-sell";
    case "HOLD": return "bg-signal-hold/10 border-signal-hold/30 text-signal-hold";
    case "WAIT": return "bg-signal-wait/10 border-signal-wait/30 text-signal-wait";
    default: return "bg-text-muted/10 border-text-muted/30 text-text-muted";
  }
}

export function getRiskColor(risk: string): string {
  switch (risk) {
    case "LOW": return "text-risk-low";
    case "MEDIUM": return "text-risk-medium";
    case "HIGH": return "text-risk-high";
    case "CRITICAL": return "text-risk-critical";
    default: return "text-text-secondary";
  }
}

export function getSentimentColor(score: number): string {
  if (score > 0.2) return "text-brand-green";
  if (score < -0.2) return "text-brand-red";
  return "text-brand-yellow";
}

export function timeAgo(timestamp: string): string {
  const now = Date.now();
  const then = new Date(timestamp).getTime();
  const diff = now - then;
  if (diff < 60_000) return `${Math.floor(diff / 1000)}s ago`;
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)}m ago`;
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)}h ago`;
  return `${Math.floor(diff / 86_400_000)}d ago`;
}
