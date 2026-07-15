from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry.sdk.trace import TracerProvider as SDKTracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)

if TYPE_CHECKING:
    pass

logger = logging.getLogger("chronos.tracing")

_provider: SDKTracerProvider | None = None


class TracingProvider:
    def __init__(self) -> None:
        self._provider: SDKTracerProvider | None = None
        self._initialized = False

    def setup(
        self,
        service_name: str = "chronos",
        enable_console_export: bool = False,
        otlp_endpoint: str | None = None,
    ) -> None:
        global _provider
        if self._initialized:
            return

        resource = Resource.create({SERVICE_NAME: service_name})
        provider = SDKTracerProvider(resource=resource)

        if enable_console_export:
            processor = BatchSpanProcessor(ConsoleSpanExporter())
            provider.add_span_processor(processor)

        if otlp_endpoint:
            try:
                from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                    OTLPSpanExporter,
                )

                exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
                provider.add_span_processor(BatchSpanProcessor(exporter))
                logger.info(
                    "OTLP tracing exporter configured",
                    extra={"endpoint": otlp_endpoint},
                )
            except Exception:
                logger.warning("Failed to configure OTLP exporter")

        trace.set_tracer_provider(provider)
        self._provider = provider
        _provider = provider
        self._initialized = True
        logger.info(
            "Tracing initialized",
            extra={
                "service": service_name,
                "console_export": enable_console_export,
                "otlp": otlp_endpoint is not None,
            },
        )

    def shutdown(self) -> None:
        global _provider
        if _provider:
            _provider.shutdown()
            _provider = None
            self._initialized = False
            logger.info("Tracing shut down")

    @property
    def is_configured(self) -> bool:
        return self._initialized


tracing_provider = TracingProvider()


def get_tracer(name: str = "chronos") -> trace.Tracer:
    return trace.get_tracer(name)


def setup_tracing(
    service_name: str = "chronos",
    enable_console_export: bool = False,
    otlp_endpoint: str | None = None,
) -> None:
    tracing_provider.setup(
        service_name=service_name,
        enable_console_export=enable_console_export,
        otlp_endpoint=otlp_endpoint,
    )
