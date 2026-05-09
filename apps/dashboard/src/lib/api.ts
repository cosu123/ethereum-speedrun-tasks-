const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}/api/v1${path}`, {
    next: { revalidate: 10 },
  });
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`);
  return res.json();
}

export const api = {
  getAssets: () => fetchJSON<unknown[]>("/market/assets"),
  getCandles: (symbol: string, interval = "1h", limit = 200) =>
    fetchJSON<unknown[]>(`/market/candles/${symbol}?interval=${interval}&limit=${limit}`),
  getTicker: (symbol: string) => fetchJSON<unknown>(`/market/ticker/${symbol}`),

  getPortfolio: () => fetchJSON<unknown>("/trading/portfolio"),
  getPositions: () => fetchJSON<unknown[]>("/trading/positions"),
  getOrders: (limit = 50) => fetchJSON<unknown[]>(`/trading/orders?limit=${limit}`),
  getPnlHistory: (limit = 168) => fetchJSON<unknown[]>(`/trading/pnl-history?limit=${limit}`),

  getAgentsStatus: () => fetchJSON<unknown>("/agents/status"),
  getConsensus: (symbol: string) => fetchJSON<unknown>(`/agents/consensus/${symbol}`),
  getReasoning: (symbol: string, limit = 20) =>
    fetchJSON<unknown[]>(`/agents/reasoning/${symbol}?limit=${limit}`),
  triggerAnalysis: (symbol: string) =>
    fetch(`${API_BASE}/api/v1/agents/analyze/${symbol}`, { method: "POST" }).then((r) => r.json()),

  getNewsFeed: (limit = 50) => fetchJSON<unknown[]>(`/news/feed?limit=${limit}`),
  getSentiment: (symbol: string) => fetchJSON<unknown[]>(`/news/sentiment/${symbol}`),

  runSimulation: (symbol: string, horizon = 24) =>
    fetch(`${API_BASE}/api/v1/simulation/run/${symbol}?horizon_hours=${horizon}`, {
      method: "POST",
    }).then((r) => r.json()),
  getLatestSimulation: (symbol: string) =>
    fetchJSON<unknown>(`/simulation/latest/${symbol}`),
};
