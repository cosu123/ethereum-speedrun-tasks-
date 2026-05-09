export type SignalType = "BUY" | "SELL" | "HOLD" | "WAIT";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export interface AgentOutput {
  agent: string;
  signal: SignalType;
  confidence: number;
  score: number;
  reasoning: string;
  risk_level: RiskLevel;
  timestamp: string;
  supporting_data: Record<string, unknown>;
}

export interface SwarmConsensus {
  symbol: string;
  signal: SignalType;
  confidence: number;
  final_score: number;
  agent_scores: Record<string, AgentScore>;
  explanation: string;
  recommended_size_pct: number | null;
  stop_loss_pct: number | null;
  take_profit_pct: number | null;
  risk_level: RiskLevel;
  timestamp: string;
}

export interface AgentScore {
  signal: SignalType;
  confidence: number;
  score: number;
  weight: number;
  weighted_contribution: number;
}

export interface Candle {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface PortfolioStats {
  portfolio_value: number;
  cash_balance: number;
  positions_value: number;
  daily_pnl: number;
  total_pnl: number;
  total_pnl_pct: number;
  drawdown_pct: number;
  win_rate: number;
  sharpe_ratio: number;
  profit_factor: number;
  total_trades: number;
  open_positions: number;
  timestamp: string;
}

export interface Position {
  id: string;
  asset_id: string;
  side: "BUY" | "SELL";
  quantity: number;
  entry_price: number;
  current_price: number | null;
  unrealized_pnl: number | null;
  status: string;
  created_at: string;
}

export interface NewsEvent {
  id: string;
  time: string;
  title: string;
  summary: string | null;
  url: string | null;
  source: string | null;
  sentiment_score: number | null;
  sentiment_label: string | null;
  keywords: string[];
}

export interface SimulationScenario {
  name: string;
  probability: number;
  expected_return_pct: number;
  expected_price: number;
  description: string;
  action: string;
  drivers: string[];
}

export interface SimulationResult {
  asset_symbol: string;
  current_price: number;
  horizon_hours: number;
  mean_return_pct: number;
  std_return_pct: number;
  var_95_pct: number;
  probability_positive: number;
  probability_negative: number;
  scenarios: SimulationScenario[];
  path_percentiles: Record<string, number[]>;
  timestamp: string;
}

export interface WsMessage {
  type: string;
  symbol?: string;
  data?: unknown;
  consensus?: Partial<SwarmConsensus>;
  agents?: Partial<AgentOutput>[];
}
