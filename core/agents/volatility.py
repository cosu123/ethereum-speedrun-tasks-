"""Volatility Agent - regime detection, compression/expansion."""
import pandas as pd
import numpy as np
from typing import Any
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()


class VolatilityAgent(BaseAgent):
    name = "VolatilityAgent"

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        candles = context.get("candles_1h", [])
        if len(candles) < 24:
            return self._build_output(
                "WAIT", 0.2, 0.3,
                f"Insufficient data for volatility analysis: {len(candles)} candles",
                "HIGH",
            )

        try:
            df = pd.DataFrame(candles)
            df["close"] = df["close"].astype(float)
            df["high"] = df["high"].astype(float)
            df["low"] = df["low"].astype(float)

            returns = df["close"].pct_change().dropna()

            # Realized volatility (24h, annualized)
            vol_24h = returns.tail(24).std() * np.sqrt(8760)
            vol_7d = returns.tail(168).std() * np.sqrt(8760) if len(returns) >= 168 else vol_24h

            # ATR-based volatility
            tr = pd.DataFrame()
            tr["hl"] = df["high"] - df["low"]
            tr["hc"] = (df["high"] - df["close"].shift(1)).abs()
            tr["lc"] = (df["low"] - df["close"].shift(1)).abs()
            atr = tr.max(axis=1).rolling(14).mean().iloc[-1]
            atr_pct = atr / df["close"].iloc[-1]

            # Bollinger Band width (compression indicator)
            sma20 = df["close"].rolling(20).mean()
            std20 = df["close"].rolling(20).std()
            bb_width = (2 * std20 / sma20).iloc[-1]
            bb_width_avg = (2 * std20 / sma20).rolling(50).mean().iloc[-1]

            # Regime detection
            is_compressed = bb_width < bb_width_avg * 0.8
            is_expanding = bb_width > bb_width_avg * 1.3

            # Z-score of current vol vs historical
            vol_z = (vol_24h - vol_7d) / (vol_7d * 0.3 + 0.001)

            if vol_24h > 2.0:  # >200% annualized = extreme
                risk_level = "CRITICAL"
                signal = "WAIT"
                confidence = 0.9
                score = 0.1
                reasoning = f"Extreme volatility detected: {vol_24h:.1%} annualized. Trading halted by risk protocol."
            elif vol_24h > 1.0:
                risk_level = "HIGH"
                signal = "WAIT"
                confidence = 0.75
                score = 0.25
                reasoning = f"High volatility regime: {vol_24h:.1%} annualized. Elevated risk."
            elif is_compressed:
                risk_level = "MEDIUM"
                signal = "WAIT"
                confidence = 0.65
                score = 0.5
                reasoning = (
                    f"Volatility compression detected (BB width {bb_width:.3f} vs avg {bb_width_avg:.3f}). "
                    f"Potential breakout imminent. Awaiting direction."
                )
            elif is_expanding and vol_z > 1.5:
                risk_level = "HIGH"
                signal = "HOLD"
                confidence = 0.6
                score = 0.4
                reasoning = (
                    f"Volatility expansion in progress. ATR={atr_pct:.2%} of price. "
                    f"Avoid new positions during expansion."
                )
            else:
                risk_level = "LOW"
                signal = "HOLD"
                confidence = 0.55
                score = 0.55
                reasoning = (
                    f"Normal volatility regime: {vol_24h:.1%} annualized 24h vol. "
                    f"ATR={atr_pct:.2%}. BB width normal."
                )

            return self._build_output(
                signal, confidence, score, reasoning, risk_level,
                {
                    "volatility_24h_annualized": round(float(vol_24h), 4),
                    "volatility_7d_annualized": round(float(vol_7d), 4),
                    "atr_pct": round(float(atr_pct), 4),
                    "bb_width": round(float(bb_width), 4),
                    "bb_width_avg": round(float(bb_width_avg), 4),
                    "is_compressed": bool(is_compressed),
                    "is_expanding": bool(is_expanding),
                    "vol_z_score": round(float(vol_z), 3),
                },
            )

        except Exception as e:
            logger.error("volatility_agent_error", symbol=symbol, error=str(e))
            return self._build_output("WAIT", 0.3, 0.3, f"Volatility analysis error: {e}", "HIGH")
