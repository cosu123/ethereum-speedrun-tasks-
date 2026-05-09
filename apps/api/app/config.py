from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    app_name: str = "Swarm Terminal API"
    environment: str = "development"
    log_level: str = "INFO"
    secret_key: str = "supersecretkey-change-in-production"
    cors_origins: str = "http://localhost:3000"

    # Database
    database_url: str = "postgresql+asyncpg://swarm:swarmpassword@localhost:5432/swarm_terminal"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Redis
    redis_url: str = "redis://:redispassword@localhost:6379/0"

    # AI APIs
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Exchange APIs
    binance_api_key: str = ""
    binance_secret: str = ""

    # Market Data
    coingecko_api_key: str = ""
    cryptocompare_api_key: str = ""
    polymarket_api_key: str = ""

    # Social
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "SwarmTerminal/1.0"

    # Paper Trading
    paper_trading_initial_balance: float = 100_000.0
    max_position_size_pct: float = 0.10
    max_daily_drawdown_pct: float = 0.05

    # Agent weights (must sum to 1.0)
    weight_technical: float = 0.20
    weight_orderflow: float = 0.20
    weight_polymarket: float = 0.20
    weight_sentiment: float = 0.15
    weight_news: float = 0.15
    weight_risk: float = 0.10

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
