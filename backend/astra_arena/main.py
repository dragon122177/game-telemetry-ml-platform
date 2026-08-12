from __future__ import annotations

import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest
from sqlalchemy import text
from starlette.middleware.base import RequestResponseEndpoint

from astra_arena.api.router import router
from astra_arena.config import Settings, get_settings
from astra_arena.database import Database
from astra_arena.events import EventBus
from astra_arena.native import native_acceleration_enabled
from astra_arena.seed import ensure_demo_data


def create_app(settings: Settings | None = None) -> FastAPI:
    configuration = settings or get_settings()
    configuration.prepare_directories()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        database = Database(configuration.database_url)
        event_bus = EventBus(configuration.redis_url)
        application.state.database = database
        application.state.settings = configuration
        application.state.event_bus = event_bus
        await database.initialize()
        if configuration.auto_seed:
            async with database.session() as session:
                await ensure_demo_data(session, configuration)
        yield
        await event_bus.close()
        await database.close()

    app = FastAPI(
        title="AstraArena API",
        version="1.0.0",
        description="Game telemetry ingestion and ML operations API.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=configuration.allowed_origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        allow_credentials=False,
    )
    registry = CollectorRegistry()
    requests = Counter(
        "astra_http_requests_total", "HTTP requests", ["method", "status"], registry=registry
    )
    duration = Histogram(
        "astra_http_request_duration_seconds", "HTTP request latency", ["method"], registry=registry
    )

    @app.middleware("http")
    async def observe(request: Request, call_next: RequestResponseEndpoint) -> Response:
        started = time.perf_counter()
        response = await call_next(request)
        requests.labels(request.method, str(response.status_code)).inc()
        duration.labels(request.method).observe(time.perf_counter() - started)
        response.headers.update(
            {
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
            }
        )
        return response

    @app.get("/health/live", tags=["health"])
    async def health_live() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/health/ready", tags=["health"])
    async def health_ready(request: Request) -> dict[str, object]:
        async with request.app.state.database.session() as session:
            await session.execute(text("SELECT 1"))
        event_bus_ready = await request.app.state.event_bus.ready()
        return {
            "status": "ready",
            "native_acceleration": native_acceleration_enabled(),
            "event_bus": "redis" if request.app.state.event_bus.distributed else "local",
            "event_bus_ready": event_bus_ready,
            "environment": configuration.environment,
        }

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        return Response(generate_latest(registry), media_type="text/plain; version=0.0.4")

    app.include_router(router)
    return app


app = create_app()
