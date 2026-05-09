"use client";
import { useWebSocket } from "@/hooks/useWebSocket";

export function WsProvider({ children }: { children: React.ReactNode }) {
  useWebSocket("agents");
  return <>{children}</>;
}
