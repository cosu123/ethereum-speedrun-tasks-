from celery import Celery
from celery.schedules import crontab
from app.config import settings

celery_app = Celery(
    "swarm_terminal",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.collectors",
        "app.tasks.agents",
        "app.tasks.simulation",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
)

celery_app.conf.beat_schedule = {
    "collect-binance-candles": {
        "task": "app.tasks.collectors.collect_binance_candles",
        "schedule": 60.0,  # every minute
    },
    "collect-coingecko-prices": {
        "task": "app.tasks.collectors.collect_coingecko_prices",
        "schedule": 120.0,  # every 2 minutes
    },
    "collect-news": {
        "task": "app.tasks.collectors.collect_news",
        "schedule": 300.0,  # every 5 minutes
    },
    "collect-sentiment": {
        "task": "app.tasks.collectors.collect_sentiment",
        "schedule": 600.0,  # every 10 minutes
    },
    "run-swarm-analysis-eth": {
        "task": "app.tasks.agents.run_swarm_analysis",
        "schedule": 300.0,  # every 5 minutes
        "args": ("ETHUSDT",),
    },
    "run-swarm-analysis-btc": {
        "task": "app.tasks.agents.run_swarm_analysis",
        "schedule": 300.0,
        "args": ("BTCUSDT",),
    },
    "update-paper-positions": {
        "task": "app.tasks.agents.update_paper_positions",
        "schedule": 30.0,  # every 30 seconds
    },
    "run-simulation": {
        "task": "app.tasks.simulation.run_scheduled_simulation",
        "schedule": 900.0,  # every 15 minutes
    },
}
