from __future__ import annotations

import logging
from typing import Any

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider as SDKTracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

logger = logging.getLogger("chronos.exporters")


def add_otlp_exporter(
    provider: SDKTracerProvider,
    endpoint: str,
    insecure: bool = True,
) -> None:
    try:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
            OTLPSpanExporter,
        )

        exporter = OTLPSpanExporter(endpoint=endpoint, insecure=insecure)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        logger.info("OTLP exporter added", extra={"endpoint": endpoint})
    except Exception:
        logger.warning(
            "Failed to add OTLP exporter",
            extra={"endpoint": endpoint},
        )


def add_console_exporter(provider: SDKTracerProvider) -> None:
    from opentelemetry.sdk.trace.export import ConsoleSpanExporter

    provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    logger.info("Console span exporter added")


def setup_prometheus_exporter() -> None:
    try:
        from opentelemetry.exporter.prometheus import (
            PrometheusMetricReader,
        )

        reader = PrometheusMetricReader()
        provider = SDKTracerProvider(metric_reader=reader)
        trace.set_tracer_provider(provider)
        logger.info("Prometheus metric reader configured")
    except Exception:
        logger.warning("Failed to configure Prometheus exporter")
