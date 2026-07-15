import logging
import time
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import generate_latest
from slowapi.errors import RateLimitExceeded
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.router import api_router, api_v2_router, ws_router_final
from app.api.routes.health import router as health_router
from app.auth.router import router as auth_router
from app.core.config import get_settings
from app.core.lifespan import lifespan
from app.core.rate_limiter import limiter
from app.exceptions import ProductNotFoundException
from app.observability.middleware import (
    CorrelationMiddleware,
    PrometheusMiddleware,
)
from app.observability.metrics import metrics as prom_metrics
from app.observability.tracing import setup_tracing

logger = logging.getLogger("chronos.main")


async def _rate_limit_exceeded_handler(
    request: Request, exc: RateLimitExceeded
) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": f"Rate limit exceeded: {exc.detail}"},
    )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        if request.url.path.startswith("/api"):
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        logger.info(
            "HTTP request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round(duration * 1000, 2),
            },
        )
        return response


@asynccontextmanager
async def observability_lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()

    if settings.ENABLE_TRACING:
        otlp_endpoint = (
            settings.OTEL_EXPORTER_OTLP_ENDPOINT or None
        )
        setup_tracing(
            service_name=settings.OTEL_SERVICE_NAME,
            enable_console_export=settings.OTEL_ENABLE_CONSOLE_EXPORT,
            otlp_endpoint=otlp_endpoint,
        )

    logger.info(
        "Observability initialized",
        extra={
            "tracing": settings.ENABLE_TRACING,
            "prometheus": settings.ENABLE_PROMETHEUS,
        },
    )

    yield

    from app.observability.tracing import tracing_provider

    tracing_provider.shutdown()
    logger.info("Observability shut down")


def create_application() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=f"{settings.APP_NAME} API",
        version=settings.APP_VERSION,
        description=(
            "Chronos is an event-driven backend platform "
            "for temporal data orchestration. "
            "It provides a scalable foundation for building "
            "event-sourced applications "
            "with real-time processing capabilities."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
        contact={
            "name": "Chronos Team",
            "email": "team@chronos.dev",
        },
        license_info={
            "name": "MIT License",
            "url": "https://opensource.org/licenses/MIT",
        },
        openapi_tags=[
            {"name": "Health", "description": "Application health check endpoints."},
            {"name": "Products", "description": "Product CRUD operations with event sourcing."},
            {"name": "Events", "description": "Immutable event store audit endpoints."},
            {"name": "Replay", "description": "Event replay engine for state reconstruction and version comparison."},
            {"name": "Snapshots", "description": "Snapshot engine for replay optimization and aggregate state checkpoints."},
            {"name": "Cache", "description": "Redis cache statistics, health checks, and performance metrics."},
            {"name": "Compare", "description": "Version and state comparison endpoints with JSON patch support."},
            {"name": "Rollback", "description": "Event-sourced rollback operations."},
            {"name": "System", "description": "System health, metrics, benchmarks, and WebSocket connection monitoring."},
            {"name": "Observability", "description": "Prometheus metrics and observability endpoints."},
        ],
        openapi_url="/openapi.json",
    )

    application.state.limiter = limiter
    application.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router)
    application.include_router(api_v2_router)
    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(ws_router_final)
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(CorrelationMiddleware)
    application.add_middleware(PrometheusMiddleware)
    application.add_middleware(RequestLoggingMiddleware)

    @application.exception_handler(ProductNotFoundException)
    async def product_not_found_handler(request: Request, exc: ProductNotFoundException):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled exception")
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @application.get("/", tags=["Root"], include_in_schema=False)
    async def root() -> dict[str, str]:
        return {"message": "Chronos API is running"}

    @application.get(
        "/metrics",
        tags=["Observability"],
        include_in_schema=False,
    )
    async def prometheus_metrics() -> PlainTextResponse:
        return PlainTextResponse(
            content=generate_latest(prom_metrics.registry),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    return application


app = create_application()
