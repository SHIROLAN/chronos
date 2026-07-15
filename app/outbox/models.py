from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class OutboxStatus(str, Enum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


class OutboxMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    aggregate_id: str
    aggregate_type: str = "product"
    event_type: str
    payload: dict[str, Any]
    topic: str
    partition_key: str | None = None
    status: OutboxStatus = OutboxStatus.PENDING
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    sent_at: str | None = None
    attempts: int = 0
    last_error: str | None = None
    correlation_id: str | None = None
    user_id: str | None = None
