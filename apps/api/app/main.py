import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine
from app.redis_client import close_redis
from app.routers import market, agents, trading, simulation, news
from app.websockets.routes import router as ws_router

structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(
        getattr(__import__("logging"), settings.log_level)
    ),
)
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("swarm_terminal_starting", environment=settings.environment)
    yield
    await close_redis()
    await engine.dispose()
    logger.info("swarm_terminal_stopped")


app = FastAPI(
    title="Swarm Terminal API",
    description="AI Multi-Agent Market Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST routers
app.include_router(market.router, prefix="/api/v1")
app.include_router(agents.router, prefix="/api/v1")
app.include_router(trading.router, prefix="/api/v1")
app.include_router(simulation.router, prefix="/api/v1")
app.include_router(news.router, prefix="/api/v1")

# WebSocket
app.include_router(ws_router)


@app.get("/")
async def root():
    return {"name": "Swarm Terminal API", "version": "1.0.0", "status": "online"}


@app.get("/health")
async def health():
    return {"status": "healthy", "environment": settings.environment}
