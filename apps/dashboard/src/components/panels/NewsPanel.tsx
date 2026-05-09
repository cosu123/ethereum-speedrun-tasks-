"use client";
import { useEffect } from "react";
import { useSwarmStore } from "@/store/swarm";
import { api } from "@/lib/api";
import { getSentimentColor, timeAgo, cn } from "@/lib/utils";
import { motion, AnimatePresence } from "framer-motion";
import type { NewsEvent } from "@/types";

function NewsItem({ item }: { item: NewsEvent }) {
  const sentimentColor = getSentimentColor(item.sentiment_score || 0);

  return (
    <motion.div
      initial={{ opacity: 0, x: -8 }}
      animate={{ opacity: 1, x: 0 }}
      className="panel-elevated p-3 space-y-1.5 hover:border-terminal-borderHover transition-colors"
    >
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs text-text-primary leading-snug line-clamp-2 flex-1">
          {item.url ? (
            <a href={item.url} target="_blank" rel="noopener noreferrer" className="hover:text-brand-cyan">
              {item.title}
            </a>
          ) : (
            item.title
          )}
        </p>
        {item.sentiment_label && (
          <span className={cn("text-xs font-mono font-bold shrink-0", sentimentColor)}>
            {item.sentiment_label === "POSITIVE" ? "+" : item.sentiment_label === "NEGATIVE" ? "-" : "○"}
          </span>
        )}
      </div>
      <div className="flex items-center gap-3">
        {item.source && (
          <span className="text-xs text-text-muted font-mono">{item.source}</span>
        )}
        <span className="text-xs text-text-muted font-mono">{timeAgo(item.time)}</span>
        {item.keywords?.slice(0, 3).map((k) => (
          <span key={k} className="text-xs px-1.5 py-0.5 bg-terminal-border rounded font-mono text-text-muted">
            {k}
          </span>
        ))}
      </div>
    </motion.div>
  );
}

export function NewsPanel() {
  const { news, setNews } = useSwarmStore();

  useEffect(() => {
    const load = async () => {
      const data = await api.getNewsFeed(30);
      setNews(data as NewsEvent[]);
    };
    load();
    const interval = setInterval(load, 60_000);
    return () => clearInterval(interval);
  }, [setNews]);

  return (
    <div className="space-y-3">
      <h2 className="text-xs font-mono text-text-secondary tracking-widest uppercase flex items-center gap-2">
        <span className="w-1.5 h-1.5 rounded-full bg-brand-yellow animate-pulse-slow" />
        NEWS & SENTIMENT FEED
      </h2>

      <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
        <AnimatePresence mode="popLayout" initial={false}>
          {news.length > 0 ? (
            news.slice(0, 20).map((item) => (
              <NewsItem key={item.id} item={item} />
            ))
          ) : (
            <div className="panel p-6 text-center text-text-muted text-sm font-mono">
              Loading news feed...
            </div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
