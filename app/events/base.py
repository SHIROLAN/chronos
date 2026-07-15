from datetime import UTC, datetime
from typing import Any
from uuid import uuid4


class BaseEvent:
    def __init__(
        self,
        event_id: str | None = None,
        event_type: str = "",
        aggregate_type: str = "Product",
        aggregate_id: str = "",
        version: int = 1,
        timestamp: datetime | None = None,
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
        payload: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.event_id = event_id or str(uuid4())
        self.event_type = event_type
        self.aggregate_type = aggregate_type
        self.aggregate_id = aggregate_id
        self.version = version
        self.timestamp = timestamp or datetime.now(UTC)
        self.correlation_id = correlation_id or str(uuid4())
        self.trace_id = trace_id or str(uuid4())
        self.user_id = user_id or "system"
        self.payload = payload or {}
        self.metadata = metadata or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "aggregate_type": self.aggregate_type,
            "aggregate_id": self.aggregate_id,
            "version": self.version,
            "timestamp": self.timestamp.isoformat(),
            "correlation_id": self.correlation_id,
            "trace_id": self.trace_id,
            "user_id": self.user_id,
            "payload": self.payload,
            "metadata": self.metadata,
        }
