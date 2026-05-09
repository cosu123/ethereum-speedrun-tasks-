"use client";
import { cn } from "@/lib/utils";

interface MetricCardProps {
  label: string;
  value: string | number;
  subValue?: string;
  trend?: "up" | "down" | "neutral";
  glowColor?: "cyan" | "green" | "red" | "none";
  className?: string;
}

export function MetricCard({
  label,
  value,
  subValue,
  trend,
  glowColor = "none",
  className,
}: MetricCardProps) {
  const glowClass = {
    cyan: "border-glow-cyan",
    green: "border-glow-green",
    red: "border-glow-red",
    none: "",
  }[glowColor];

  const trendClass = {
    up: "text-brand-green",
    down: "text-brand-red",
    neutral: "text-text-secondary",
  };

  return (
    <div
      className={cn(
        "panel p-4 flex flex-col gap-1 transition-all duration-300",
        glowClass,
        className
      )}
    >
      <span className="text-xs font-mono text-text-secondary tracking-widest uppercase">
        {label}
      </span>
      <span
        className={cn(
          "text-2xl font-mono font-bold",
          trend ? trendClass[trend] : "text-text-primary"
        )}
      >
        {value}
      </span>
      {subValue && (
        <span className="text-xs font-mono text-text-secondary">{subValue}</span>
      )}
    </div>
  );
}
