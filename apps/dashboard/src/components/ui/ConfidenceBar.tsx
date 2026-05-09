"use client";
import { cn } from "@/lib/utils";

const CONFIDENCE_COLORS = [
  { threshold: 0.8, color: "bg-brand-green" },
  { threshold: 0.6, color: "bg-brand-cyan" },
  { threshold: 0.4, color: "bg-brand-yellow" },
  { threshold: 0, color: "bg-brand-red" },
];

export function ConfidenceBar({
  confidence,
  showLabel = true,
  className,
}: {
  confidence: number;
  showLabel?: boolean;
  className?: string;
}) {
  const colorClass =
    CONFIDENCE_COLORS.find((c) => confidence >= c.threshold)?.color ||
    "bg-brand-red";

  return (
    <div className={cn("w-full", className)}>
      {showLabel && (
        <div className="flex justify-between mb-1">
          <span className="text-xs text-text-secondary font-mono">CONFIDENCE</span>
          <span className="text-xs font-mono text-text-primary">
            {(confidence * 100).toFixed(0)}%
          </span>
        </div>
      )}
      <div className="h-1.5 w-full bg-terminal-border rounded-full overflow-hidden">
        <div
          className={cn("confidence-bar h-full", colorClass)}
          style={{ width: `${confidence * 100}%` }}
        />
      </div>
    </div>
  );
}
