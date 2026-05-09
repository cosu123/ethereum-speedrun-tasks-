"""Monte Carlo simulation engine for market scenario generation."""
import numpy as np
import pandas as pd
from typing import Any
from datetime import datetime
import structlog

logger = structlog.get_logger()


class MonteCarloEngine:
    """
    Generates probabilistic future price paths using Monte Carlo simulation.
    Uses Geometric Brownian Motion with fat tails (Student-t distribution).
    """

    def __init__(self, iterations: int = 1000):
        self.iterations = iterations

    def run(
        self,
        prices: list[float],
        horizon_hours: int = 24,
        confidence_levels: list[float] | None = None,
    ) -> dict[str, Any]:
        """
        Run Monte Carlo simulation from historical price series.

        Returns comprehensive simulation results with scenarios.
        """
        if len(prices) < 30:
            raise ValueError(f"Need at least 30 price points, got {len(prices)}")

        confidence_levels = confidence_levels or [0.05, 0.25, 0.50, 0.75, 0.95]

        series = pd.Series(prices, dtype=float)
        returns = series.pct_change().dropna()

        # GBM parameters
        mu = returns.mean()          # drift
        sigma = returns.std()        # volatility
        dt = 1 / 8760               # 1 hour in years
        current_price = series.iloc[-1]

        # Simulate paths
        rng = np.random.default_rng()
        # Use Student-t for fat tails (df=5)
        Z = rng.standard_t(df=5, size=(self.iterations, horizon_hours))
        Z = Z * sigma + mu  # scale to historical parameters

        paths = np.zeros((self.iterations, horizon_hours + 1))
        paths[:, 0] = current_price

        for t in range(1, horizon_hours + 1):
            paths[:, t] = paths[:, t - 1] * np.exp(Z[:, t - 1])

        final_prices = paths[:, -1]
        returns_at_horizon = (final_prices - current_price) / current_price

        # Statistics
        mean_return = float(np.mean(returns_at_horizon))
        std_return = float(np.std(returns_at_horizon))
        percentiles = {
            f"p{int(c * 100)}": float(np.percentile(returns_at_horizon, c * 100))
            for c in confidence_levels
        }

        var_95 = float(np.percentile(returns_at_horizon, 5))
        cvar_95 = float(returns_at_horizon[returns_at_horizon <= var_95].mean())

        # Scenario generation
        scenarios = self._generate_scenarios(
            returns_at_horizon, current_price, horizon_hours
        )

        # Path statistics for visualization
        path_percentiles = {
            f"p{int(c * 100)}": paths[
                np.argsort(final_prices)[int(c * self.iterations)]
            ].tolist()
            for c in [0.05, 0.25, 0.50, 0.75, 0.95]
        }

        return {
            "current_price": current_price,
            "horizon_hours": horizon_hours,
            "iterations": self.iterations,
            "mean_return_pct": round(mean_return * 100, 3),
            "std_return_pct": round(std_return * 100, 3),
            "var_95_pct": round(var_95 * 100, 3),
            "cvar_95_pct": round(cvar_95 * 100, 3),
            "best_case_pct": round(float(percentiles["p95"]) * 100, 3),
            "worst_case_pct": round(float(percentiles["p5"]) * 100, 3),
            "median_pct": round(float(percentiles["p50"]) * 100, 3),
            "percentiles": {k: round(v * 100, 3) for k, v in percentiles.items()},
            "scenarios": scenarios,
            "path_percentiles": path_percentiles,
            "probability_positive": float(np.mean(returns_at_horizon > 0)),
            "probability_negative": float(np.mean(returns_at_horizon < 0)),
            "drift": round(float(mu), 6),
            "volatility": round(float(sigma), 6),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _generate_scenarios(
        self,
        returns: np.ndarray,
        current_price: float,
        horizon_hours: int,
    ) -> list[dict]:
        """Generate named scenarios from simulation results."""
        scenarios = []

        # Bull case
        bull_return = float(np.percentile(returns, 80))
        scenarios.append({
            "name": "Bull Scenario",
            "probability": 0.20,
            "expected_return_pct": round(bull_return * 100, 2),
            "expected_price": round(current_price * (1 + bull_return), 4),
            "description": f"Strong upward movement: +{bull_return*100:.1f}% over {horizon_hours}h",
            "action": "BUY" if bull_return > 0.02 else "HOLD",
            "drivers": ["momentum continuation", "positive sentiment", "volume surge"],
        })

        # Base case
        median_return = float(np.percentile(returns, 50))
        scenarios.append({
            "name": "Base Case",
            "probability": 0.40,
            "expected_return_pct": round(median_return * 100, 2),
            "expected_price": round(current_price * (1 + median_return), 4),
            "description": f"Expected movement: {median_return*100:+.1f}% over {horizon_hours}h",
            "action": "HOLD",
            "drivers": ["mean reversion", "steady volume", "neutral news"],
        })

        # Bear case
        bear_return = float(np.percentile(returns, 20))
        scenarios.append({
            "name": "Bear Scenario",
            "probability": 0.20,
            "expected_return_pct": round(bear_return * 100, 2),
            "expected_price": round(current_price * (1 + bear_return), 4),
            "description": f"Downward pressure: {bear_return*100:.1f}% over {horizon_hours}h",
            "action": "SELL" if bear_return < -0.02 else "HOLD",
            "drivers": ["selling pressure", "negative momentum", "risk-off"],
        })

        # Tail risk / black swan
        tail_return = float(np.percentile(returns, 2))
        scenarios.append({
            "name": "Tail Risk",
            "probability": 0.05,
            "expected_return_pct": round(tail_return * 100, 2),
            "expected_price": round(current_price * (1 + tail_return), 4),
            "description": f"Extreme adverse event: {tail_return*100:.1f}% over {horizon_hours}h",
            "action": "SELL",
            "drivers": ["black swan event", "liquidity collapse", "panic selling"],
        })

        # Breakout scenario
        breakout_return = float(np.percentile(returns, 95))
        scenarios.append({
            "name": "Breakout",
            "probability": 0.05,
            "expected_return_pct": round(breakout_return * 100, 2),
            "expected_price": round(current_price * (1 + breakout_return), 4),
            "description": f"Breakout rally: +{breakout_return*100:.1f}% over {horizon_hours}h",
            "action": "BUY",
            "drivers": ["catalytic event", "institutional inflow", "short squeeze"],
        })

        # Flat / consolidation
        scenarios.append({
            "name": "Consolidation",
            "probability": 0.10,
            "expected_return_pct": 0.0,
            "expected_price": round(current_price, 4),
            "description": f"Sideways consolidation over {horizon_hours}h",
            "action": "WAIT",
            "drivers": ["indecision", "low volume", "range-bound"],
        })

        return scenarios
