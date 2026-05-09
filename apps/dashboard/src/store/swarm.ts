import { create } from "zustand";
import type { AgentOutput, SwarmConsensus, PortfolioStats, NewsEvent, SimulationResult, WsMessage } from "@/types";

interface SwarmState {
  // Connection
  wsConnected: boolean;
  lastUpdate: string | null;

  // Market
  activeSymbol: string;
  ticker: Record<string, unknown>;

  // Agents
  agentOutputs: AgentOutput[];
  consensus: SwarmConsensus | null;
  isAnalyzing: boolean;

  // Portfolio
  portfolio: PortfolioStats | null;

  // News
  news: NewsEvent[];

  // Simulation
  simulation: SimulationResult | null;

  // Risk
  riskFlags: string[];

  // Actions
  setWsConnected: (v: boolean) => void;
  setActiveSymbol: (s: string) => void;
  setTicker: (symbol: string, data: unknown) => void;
  updateFromWs: (msg: WsMessage) => void;
  setPortfolio: (p: PortfolioStats) => void;
  setNews: (n: NewsEvent[]) => void;
  setSimulation: (s: SimulationResult) => void;
  setIsAnalyzing: (v: boolean) => void;
}

export const useSwarmStore = create<SwarmState>((set) => ({
  wsConnected: false,
  lastUpdate: null,
  activeSymbol: "ETHUSDT",
  ticker: {},
  agentOutputs: [],
  consensus: null,
  isAnalyzing: false,
  portfolio: null,
  news: [],
  simulation: null,
  riskFlags: [],

  setWsConnected: (v) => set({ wsConnected: v }),
  setActiveSymbol: (s) => set({ activeSymbol: s }),
  setTicker: (symbol, data) =>
    set((state) => ({ ticker: { ...state.ticker, [symbol]: data } })),

  updateFromWs: (msg: WsMessage) => {
    set({ lastUpdate: new Date().toISOString() });

    if (msg.type === "swarm_consensus" && msg.consensus && msg.symbol) {
      set({ isAnalyzing: false });
      if (msg.agents) {
        set({ agentOutputs: msg.agents as AgentOutput[] });
      }
      if (msg.consensus && msg.symbol) {
        set((state) => ({
          consensus: {
            ...(state.consensus || {}),
            ...msg.consensus,
            symbol: msg.symbol!,
          } as SwarmConsensus,
        }));
      }
    }

    if (msg.type === "news_update" && Array.isArray(msg.data)) {
      set((state) => ({
        news: [...(msg.data as NewsEvent[]), ...state.news].slice(0, 100),
      }));
    }

    if (msg.type === "simulation_result" && msg.data) {
      set({ simulation: msg.data as SimulationResult });
    }
  },

  setPortfolio: (p) => set({ portfolio: p }),
  setNews: (n) => set({ news: n }),
  setSimulation: (s) => set({ simulation: s }),
  setIsAnalyzing: (v) => set({ isAnalyzing: v }),
}));
