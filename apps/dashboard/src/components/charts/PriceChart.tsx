"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useSwarmStore } from "@/store/swarm";
import { formatPrice } from "@/lib/utils";
import type { Candle } from "@/types";

export function PriceChart() {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<unknown>(null);
  const seriesRef = useRef<unknown>(null);
  const { activeSymbol } = useSwarmStore();
  const [currentPrice, setCurrentPrice] = useState<number | null>(null);
  const [priceChange, setPriceChange] = useState<number | null>(null);

  useEffect(() => {
    let isMounted = true;

    const initChart = async () => {
      if (!containerRef.current) return;

      try {
        const { createChart, ColorType, CandlestickSeries } = await import("lightweight-charts");

        const chart = createChart(containerRef.current, {
          width: containerRef.current.clientWidth,
          height: 320,
          layout: {
            background: { type: ColorType.Solid, color: "#080B11" },
            textColor: "#8B949E",
          },
          grid: {
            vertLines: { color: "#0D1117" },
            horzLines: { color: "#0D1117" },
          },
          crosshair: {
            mode: 1,
            vertLine: { color: "#00D4FF", width: 1, style: 3 },
            horzLine: { color: "#00D4FF", width: 1, style: 3 },
          },
          rightPriceScale: {
            borderColor: "#21262D",
          },
          timeScale: {
            borderColor: "#21262D",
            timeVisible: true,
            secondsVisible: false,
          },
        });

        const series = chart.addSeries(CandlestickSeries, {
          upColor: "#00FF88",
          downColor: "#FF4444",
          borderUpColor: "#00FF88",
          borderDownColor: "#FF4444",
          wickUpColor: "#00FF88",
          wickDownColor: "#FF4444",
        });

        chartRef.current = chart;
        seriesRef.current = series;

        // Load data
        const candles = await api.getCandles(activeSymbol, "1h", 200);
        if (!isMounted) return;

        const formatted = (candles as Candle[]).map((c) => ({
          time: Math.floor(new Date(c.time).getTime() / 1000) as unknown as import("lightweight-charts").UTCTimestamp,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        }));

        series.setData(formatted);

        if (formatted.length > 0) {
          const latest = formatted[formatted.length - 1];
          const first = formatted[0];
          setCurrentPrice(latest.close);
          setPriceChange(((latest.close - first.close) / first.close) * 100);
        }

        chart.timeScale().fitContent();

        // Resize observer
        const resizeObserver = new ResizeObserver(() => {
          if (containerRef.current) {
            chart.applyOptions({ width: containerRef.current.clientWidth });
          }
        });
        if (containerRef.current) resizeObserver.observe(containerRef.current);

        return () => {
          resizeObserver.disconnect();
        };
      } catch (e) {
        console.error("Chart init error:", e);
      }
    };

    initChart();
    return () => {
      isMounted = false;
      if (chartRef.current) {
        (chartRef.current as { remove: () => void }).remove();
        chartRef.current = null;
      }
    };
  }, [activeSymbol]);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-xs font-mono text-text-secondary tracking-widest uppercase flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-brand-green animate-pulse-slow" />
          {activeSymbol} PRICE CHART
        </h2>
        <div className="flex items-center gap-4">
          {currentPrice && (
            <span className="text-lg font-mono font-bold text-text-primary">
              ${formatPrice(currentPrice)}
            </span>
          )}
          {priceChange !== null && (
            <span className={`text-sm font-mono ${priceChange >= 0 ? "text-brand-green" : "text-brand-red"}`}>
              {priceChange >= 0 ? "+" : ""}{priceChange.toFixed(2)}%
            </span>
          )}
        </div>
      </div>

      <div className="panel p-2 overflow-hidden">
        <div ref={containerRef} className="w-full" />
      </div>
    </div>
  );
}
