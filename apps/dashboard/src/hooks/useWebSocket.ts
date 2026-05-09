"use client";
import { useEffect, useRef } from "react";
import { useSwarmStore } from "@/store/swarm";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

export function useWebSocket(topic: string = "global") {
  const ws = useRef<WebSocket | null>(null);
  const { setWsConnected, updateFromWs } = useSwarmStore();
  const reconnectTimer = useRef<ReturnType<typeof setTimeout>>();

  useEffect(() => {
    let isMounted = true;

    function connect() {
      if (!isMounted) return;

      try {
        ws.current = new WebSocket(`${WS_BASE}/ws/${topic}`);

        ws.current.onopen = () => {
          if (isMounted) setWsConnected(true);
        };

        ws.current.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            if (msg !== "pong") updateFromWs(msg);
          } catch {}
        };

        ws.current.onclose = () => {
          if (isMounted) {
            setWsConnected(false);
            reconnectTimer.current = setTimeout(connect, 3000);
          }
        };

        ws.current.onerror = () => {
          ws.current?.close();
        };
      } catch {}
    }

    connect();

    // Heartbeat
    const heartbeat = setInterval(() => {
      if (ws.current?.readyState === WebSocket.OPEN) {
        ws.current.send("ping");
      }
    }, 30_000);

    return () => {
      isMounted = false;
      clearInterval(heartbeat);
      clearTimeout(reconnectTimer.current);
      ws.current?.close();
    };
  }, [topic, setWsConnected, updateFromWs]);
}
