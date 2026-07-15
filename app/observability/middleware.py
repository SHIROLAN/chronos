from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.observability.metrics import metrics


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        method = request.method
        path = request.url.path
        route = self._get_route(request)
        labels = {"method": method, "endpoint": route}

        metrics.http_requests_in_progress.labels(**labels).inc()
        start = time.perf_counter()

        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception:
            status_code = 500
            raise
        finally:
            duration = time.perf_counter() - start
            metrics.http_requests_total.labels(
                method=method,
                endpoint=route,
                status_code=str(status_code),
            ).inc()
            metrics.http_request_duration_seconds.labels(
                method=method,
                endpoint=route,
            ).observe(duration)
            metrics.http_requests_in_progress.labels(**labels).dec()

            if status_code >= 400:
                metrics.http_requests_errors_total.labels(
                    method=method,
                    endpoint=route,
                    status_code=str(status_code),
                ).inc()

            status_range = f"{status_code // 100}xx"
            metrics.http_response_status_total.labels(
                status_range=status_range,
            ).inc()

    @staticmethod
    def _get_route(request: Request) -> str:
        route = request.url.path
        for pattern in (
            "/products/",
            "/events/",
            "/snapshots/",
            "/replay/",
            "/rollback/",
        ):
            if pattern in route:
                idx = route.index(pattern)
                base = route[:idx]
                suffix = route[idx + len(pattern) - 1 :]
                parts = suffix.split("/")
                if len(parts) > 1:
                    return f"{base}{pattern}:id"
        return route


class CorrelationMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        correlation_id = request.headers.get("X-Correlation-ID")
        if not correlation_id:
            correlation_id = str(uuid.uuid4())

        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response
