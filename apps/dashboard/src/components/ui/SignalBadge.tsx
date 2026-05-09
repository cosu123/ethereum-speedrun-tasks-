"use client";
import { cn, getSignalBg } from "@/lib/utils";
import type { SignalType } from "@/types";

const SIGNAL_ICONS: Record<SignalType, string> = {
  BUY: "▲",
  SELL: "▼",
  HOLD: "◆",
  WAIT: "◉",
};

export function SignalBadge({
  signal,
  size = "md",
  className,
}: {
  signal: SignalType;
  size?: "sm" | "md" | "lg";
  className?: string;
}) {
  const sizeClasses = {
    sm: "text-xs px-1.5 py-0.5",
    md: "text-sm px-2.5 py-1",
    lg: "text-base px-4 py-1.5",
  };

  return (
    <span
      className={cn(
        "signal-badge font-mono font-bold tracking-wider border",
        getSignalBg(signal),
        sizeClasses[size],
        className
      )}
    >
      <span className="mr-1">{SIGNAL_ICONS[signal]}</span>
      {signal}
    </span>
  );
}
