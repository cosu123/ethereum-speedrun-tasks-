"""Technical Analysis Agent - RSI, MACD, EMA, momentum."""
import pandas as pd
import numpy as np
from typing import Any
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()


class TechnicalAnalysisAgent(BaseAgent):
    name = "TechnicalAnalysisAgent"

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        candles = context.get("candles_1h", [])
        if len(candles) < 50:
            return self._build_output(
                "WAIT", 0.3, 0.3,
                f"Insufficient candle data for {symbol}: {len(candles)} candles",
                "MEDIUM",
            )

        try:
            df = pd.DataFrame(candles)
            df["close"] = df["close"].astype(float)
            df["high"] = df["high"].astype(float)
            df["low"] = df["low"].astype(float)
            df["volume"] = df["volume"].astype(float)

            signals = []
            scores = []

            # RSI
            rsi = self._rsi(df["close"], 14)
            latest_rsi = rsi.iloc[-1]
            if latest_rsi < 30:
                signals.append("BUY"); scores.append(0.8)
            elif latest_rsi > 70:
                signals.append("SELL"); scores.append(0.8)
            elif 30 <= latest_rsi <= 45:
                signals.append("BUY"); scores.append(0.6)
            elif 55 <= latest_rsi <= 70:
                signals.append("SELL"); scores.append(0.6)
            else:
                signals.append("HOLD"); scores.append(0.5)

            # MACD
            macd_line, signal_line, histogram = self._macd(df["close"])
            latest_hist = histogram.iloc[-1]
            prev_hist = histogram.iloc[-2]
            if latest_hist > 0 and prev_hist < 0:
                signals.append("BUY"); scores.append(0.75)
            elif latest_hist < 0 and prev_hist > 0:
                signals.append("SELL"); scores.append(0.75)
            elif latest_hist > prev_hist:
                signals.append("BUY"); scores.append(0.55)
            else:
                signals.append("SELL"); scores.append(0.55)

            # EMA trend
            ema20 = df["close"].ewm(span=20).mean().iloc[-1]
            ema50 = df["close"].ewm(span=50).mean().iloc[-1]
            current_price = df["close"].iloc[-1]

            if ema20 > ema50 and current_price > ema20:
                signals.append("BUY"); scores.append(0.7)
            elif ema20 < ema50 and current_price < ema20:
                signals.append("SELL"); scores.append(0.7)
            else:
                signals.append("HOLD"); scores.append(0.5)

            # Volume trend
            vol_ma = df["volume"].rolling(20).mean().iloc[-1]
            current_vol = df["volume"].iloc[-1]
            volume_surge = current_vol > vol_ma * 1.5

            # Aggregate
            buy_count = signals.count("BUY")
            sell_count = signals.count("SELL")
            hold_count = signals.count("HOLD")

            if buy_count > sell_count and buy_count > hold_count:
                final_signal = "BUY"
            elif sell_count > buy_count and sell_count > hold_count:
                final_signal = "SELL"
            else:
                final_signal = "HOLD"

            avg_score = sum(scores) / len(scores) if scores else 0.5
            confidence = min(0.95, avg_score + (0.1 if volume_surge else 0))

            # Risk assessment
            volatility = df["close"].pct_change().std() * np.sqrt(24)
            risk_level = "HIGH" if volatility > 0.05 else "MEDIUM" if volatility > 0.02 else "LOW"

            reasoning = (
                f"RSI={latest_rsi:.1f} ({'oversold' if latest_rsi < 30 else 'overbought' if latest_rsi > 70 else 'neutral'}), "
                f"MACD histogram={'positive' if latest_hist > 0 else 'negative'} "
                f"({'bullish crossover' if latest_hist > 0 and prev_hist < 0 else 'bearish crossover' if latest_hist < 0 and prev_hist > 0 else 'trending'}), "
                f"EMA20={'above' if ema20 > ema50 else 'below'} EMA50, "
                f"Price {'above' if current_price > ema20 else 'below'} EMA20. "
                f"Volume {'surge detected' if volume_surge else 'normal'}. "
                f"Volatility: {volatility:.2%}."
            )

            return self._build_output(
                final_signal, confidence, avg_score, reasoning, risk_level,
                {
                    "rsi": round(latest_rsi, 2),
                    "macd_histogram": round(float(latest_hist), 6),
                    "ema20": round(float(ema20), 4),
                    "ema50": round(float(ema50), 4),
                    "current_price": round(float(current_price), 4),
                    "volume_surge": volume_surge,
                    "volatility_24h": round(float(volatility), 4),
                    "signals_breakdown": {"buy": buy_count, "sell": sell_count, "hold": hold_count},
                },
            )

        except Exception as e:
            logger.error("technical_agent_error", symbol=symbol, error=str(e))
            return self._build_output("WAIT", 0.2, 0.2, f"Analysis error: {e}", "HIGH")

    def _rsi(self, series: pd.Series, period: int = 14) -> pd.Series:
        delta = series.diff()
        gain = delta.where(delta > 0, 0).rolling(period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
        rs = gain / loss.replace(0, 1e-10)
        return 100 - (100 / (1 + rs))

    def _macd(
        self, series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
    ) -> tuple[pd.Series, pd.Series, pd.Series]:
        ema_fast = series.ewm(span=fast).mean()
        ema_slow = series.ewm(span=slow).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal).mean()
        histogram = macd_line - signal_line
        return macd_line, signal_line, histogram
