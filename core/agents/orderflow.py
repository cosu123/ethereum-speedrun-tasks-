"""Order Flow Agent - orderbook imbalance, spread, liquidity."""
from typing import Any
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()


class OrderFlowAgent(BaseAgent):
    name = "OrderFlowAgent"

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        orderbook = context.get("orderbook", {})
        ticker = context.get("ticker", {})

        if not orderbook:
            return self._build_output(
                "WAIT", 0.2, 0.2,
                f"No orderbook data available for {symbol}",
                "MEDIUM",
            )

        try:
            bids = orderbook.get("bids", [])
            asks = orderbook.get("asks", [])
            imbalance = self._safe_float(orderbook.get("imbalance", 0))
            spread = self._safe_float(orderbook.get("spread", 0))
            best_bid = self._safe_float(orderbook.get("best_bid", 0))
            best_ask = self._safe_float(orderbook.get("best_ask", 0))

            signals = []
            data_points = {}

            # Imbalance analysis
            if imbalance > 0.3:
                signals.append(("BUY", 0.75, "Strong bid-side dominance"))
            elif imbalance > 0.15:
                signals.append(("BUY", 0.6, "Moderate bid pressure"))
            elif imbalance < -0.3:
                signals.append(("SELL", 0.75, "Strong ask-side dominance"))
            elif imbalance < -0.15:
                signals.append(("SELL", 0.6, "Moderate ask pressure"))
            else:
                signals.append(("HOLD", 0.5, "Balanced orderbook"))

            data_points["imbalance"] = round(imbalance, 4)

            # Spread analysis
            if best_bid > 0 and best_ask > 0:
                spread_pct = spread / best_bid * 100
                data_points["spread_pct"] = round(spread_pct, 4)

                if spread_pct > 0.5:
                    signals.append(("WAIT", 0.7, f"High spread {spread_pct:.3f}% indicates low liquidity"))
                elif spread_pct < 0.05:
                    signals.append(("BUY", 0.6, "Tight spread indicates high liquidity"))
                else:
                    signals.append(("HOLD", 0.5, "Normal spread"))

            # Bid/ask wall analysis
            if bids and asks:
                bid_depth = sum(b[1] for b in bids[:5])
                ask_depth = sum(a[1] for a in asks[:5])
                wall_ratio = bid_depth / ask_depth if ask_depth > 0 else 1.0
                data_points["bid_depth"] = round(bid_depth, 4)
                data_points["ask_depth"] = round(ask_depth, 4)
                data_points["wall_ratio"] = round(wall_ratio, 4)

                if wall_ratio > 2.0:
                    signals.append(("BUY", 0.7, "Strong bid wall detected"))
                elif wall_ratio < 0.5:
                    signals.append(("SELL", 0.7, "Strong ask wall detected"))

            # Aggregate
            buy_signals = [s for s in signals if s[0] == "BUY"]
            sell_signals = [s for s in signals if s[0] == "SELL"]
            wait_signals = [s for s in signals if s[0] == "WAIT"]

            if wait_signals and wait_signals[0][1] > 0.6:
                final_signal = "WAIT"
                confidence = wait_signals[0][1]
                score = 0.3
                reasoning = "; ".join(s[2] for s in wait_signals)
                risk_level = "HIGH"
            elif len(buy_signals) > len(sell_signals):
                avg_conf = sum(s[1] for s in buy_signals) / len(buy_signals)
                final_signal = "BUY"
                confidence = avg_conf
                score = avg_conf
                reasoning = "; ".join(s[2] for s in buy_signals)
                risk_level = "MEDIUM"
            elif len(sell_signals) > len(buy_signals):
                avg_conf = sum(s[1] for s in sell_signals) / len(sell_signals)
                final_signal = "SELL"
                confidence = avg_conf
                score = 1 - avg_conf
                reasoning = "; ".join(s[2] for s in sell_signals)
                risk_level = "MEDIUM"
            else:
                final_signal = "HOLD"
                confidence = 0.5
                score = 0.5
                reasoning = "Orderbook shows balanced conditions"
                risk_level = "LOW"

            return self._build_output(
                final_signal, confidence, score, reasoning, risk_level, data_points
            )

        except Exception as e:
            logger.error("orderflow_agent_error", symbol=symbol, error=str(e))
            return self._build_output("WAIT", 0.2, 0.2, f"Analysis error: {e}", "HIGH")
