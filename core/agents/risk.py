"""Risk Agent - exposure, drawdown, position sizing."""
from typing import Any
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()


class RiskAgent(BaseAgent):
    name = "RiskAgent"

    def __init__(
        self,
        max_drawdown_pct: float = 0.05,
        max_position_size_pct: float = 0.10,
        max_daily_loss_pct: float = 0.03,
    ):
        self.max_drawdown_pct = max_drawdown_pct
        self.max_position_size_pct = max_position_size_pct
        self.max_daily_loss_pct = max_daily_loss_pct

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        portfolio = context.get("portfolio", {})
        volatility_data = context.get("volatility_data", {})
        orderbook = context.get("orderbook", {})

        try:
            current_drawdown = abs(self._safe_float(portfolio.get("drawdown_pct", 0)))
            daily_pnl_pct = self._safe_float(portfolio.get("daily_pnl_pct", 0))
            open_positions = int(portfolio.get("open_positions", 0))
            portfolio_value = self._safe_float(portfolio.get("portfolio_value", 100000))
            positions_value = self._safe_float(portfolio.get("positions_value", 0))

            risk_flags = []
            blocking = False

            # Drawdown check
            if current_drawdown >= self.max_drawdown_pct:
                risk_flags.append(f"MAX DRAWDOWN REACHED: {current_drawdown:.2%} >= {self.max_drawdown_pct:.2%}")
                blocking = True

            # Daily loss check
            if daily_pnl_pct <= -self.max_daily_loss_pct:
                risk_flags.append(f"DAILY LOSS LIMIT: {daily_pnl_pct:.2%}")
                blocking = True

            # Concentration check
            exposure_pct = positions_value / portfolio_value if portfolio_value > 0 else 0
            if exposure_pct > 0.8:
                risk_flags.append(f"HIGH CONCENTRATION: {exposure_pct:.1%} of portfolio deployed")

            # Volatility lock
            vol_24h = self._safe_float(volatility_data.get("volatility_24h_annualized", 0))
            if vol_24h > 2.0:
                risk_flags.append(f"VOLATILITY LOCK: {vol_24h:.0%} annualized vol")
                blocking = True

            # Spread filter
            spread_pct = self._safe_float(orderbook.get("spread_pct", 0) if orderbook else 0)
            if spread_pct > 1.0:
                risk_flags.append(f"SPREAD TOO WIDE: {spread_pct:.3f}%")

            # Position sizing recommendation
            if blocking:
                signal = "WAIT"
                confidence = 0.95
                score = 0.05
                risk_level = "CRITICAL"
            elif risk_flags:
                signal = "HOLD"
                confidence = 0.75
                score = 0.35
                risk_level = "HIGH"
            elif current_drawdown > self.max_drawdown_pct * 0.7:
                signal = "HOLD"
                confidence = 0.65
                score = 0.4
                risk_level = "MEDIUM"
            else:
                signal = "HOLD"
                confidence = 0.6
                score = 0.6
                risk_level = "LOW"

            max_safe_size = self.max_position_size_pct * (1 - current_drawdown / self.max_drawdown_pct)
            max_safe_size = max(0, min(self.max_position_size_pct, max_safe_size))

            reasoning = (
                f"Risk assessment: drawdown={current_drawdown:.2%} "
                f"(limit={self.max_drawdown_pct:.2%}), "
                f"daily_pnl={daily_pnl_pct:.2%}, "
                f"exposure={exposure_pct:.1%}, "
                f"open_positions={open_positions}. "
                f"{'BLOCKING: ' + '; '.join(risk_flags) if blocking else 'Flags: ' + ('; '.join(risk_flags) if risk_flags else 'None') + '. Risk acceptable.'}. "
                f"Max safe position size: {max_safe_size:.1%}."
            )

            return self._build_output(
                signal, confidence, score, reasoning, risk_level,
                {
                    "current_drawdown_pct": round(current_drawdown, 4),
                    "daily_pnl_pct": round(daily_pnl_pct, 4),
                    "exposure_pct": round(exposure_pct, 4),
                    "open_positions": open_positions,
                    "max_safe_position_size": round(max_safe_size, 4),
                    "risk_flags": risk_flags,
                    "blocking": blocking,
                },
            )

        except Exception as e:
            logger.error("risk_agent_error", symbol=symbol, error=str(e))
            return self._build_output("WAIT", 0.9, 0.1, f"Risk analysis error: {e}", "CRITICAL")
