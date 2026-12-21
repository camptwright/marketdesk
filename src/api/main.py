"""FastAPI app entrypoint. Dockerfile's CMD points uvicorn at
`src.api.main:app`.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.routers import (
    alerts,
    health,
    history,
    insights,
    movers,
    portfolio,
    positions,
    quotes,
    watchlist,
)
from src.data.db_client import dispose_engine
from src.scheduler.app import shutdown_scheduler, start_scheduler
from src.utils.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    start_scheduler()
    yield
    shutdown_scheduler()
    await dispose_engine()


# No public docs: the API is internet-facing and the schema maps every endpoint.
app = FastAPI(
    title="marketdesk", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None
)

app.include_router(health.router)
app.include_router(quotes.router)
app.include_router(watchlist.router)
app.include_router(positions.router)
app.include_router(portfolio.router)
app.include_router(movers.router)
app.include_router(history.router)
app.include_router(insights.router)
app.include_router(alerts.router)
