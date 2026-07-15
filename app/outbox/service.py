import logging
from typing import Any

from app.events.base import BaseEvent
from app.kafka.topics import TOPIC_PRODUCT_EVENTS
from app.observability.metrics import metrics as prom_metrics
from app.outbox.models import OutboxMessage, OutboxStatus
from app.outbox.repository import OutboxRepository

logger = logging.getLogger("chronos.outbox_service")


class OutboxService:
    def __init__(
        self,
        repository: OutboxRepository | None = None,
    ) -> None:
        self.repository = repository or OutboxRepository()

    async def store_event(
        self,
        event: BaseEvent,
        topic: str = TOPIC_PRODUCT_EVENTS,
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> str:
        message = OutboxMessage(
            aggregate_id=event.aggregate_id,
            event_type=event.event_type,
            payload=event.to_dict(),
            topic=topic,
            partition_key=event.aggregate_id,
            correlation_id=correlation_id,
            user_id=user_id,
        )
        message_id = await self.repository.save(message)

        prom_metrics.outbox_messages_total.labels(
            status=OutboxStatus.PENDING.value,
        ).inc()

        logger.info(
            "Event stored in outbox",
            extra={
                "message_id": message_id,
                "event_id": event.event_id,
                "event_type": event.event_type,
                "aggregate_id": event.aggregate_id,
            },
        )
        return message_id

    async def store_raw(
        self,
        payload: dict[str, Any],
        topic: str,
        event_type: str,
        aggregate_id: str,
        partition_key: str | None = None,
        correlation_id: str | None = None,
    ) -> str:
        message = OutboxMessage(
            aggregate_id=aggregate_id,
            event_type=event_type,
            payload=payload,
            topic=topic,
            partition_key=partition_key or aggregate_id,
            correlation_id=correlation_id,
        )
        return await self.repository.save(message)

    async def get_pending(
        self, limit: int = 100
    ) -> list[OutboxMessage]:
        return await self.repository.get_pending(limit)

    async def mark_sent(self, message_id: str) -> None:
        await self.repository.mark_sent(message_id)
        prom_metrics.outbox_messages_total.labels(
            status=OutboxStatus.SENT.value,
        ).inc()

    async def mark_failed(
        self, message_id: str, error: str, max_attempts: int = 5
    ) -> None:
        repo_status = await self.repository.mark_failed(message_id, error, max_attempts)
        prom_metrics.outbox_messages_total.labels(
            status=repo_status.value if repo_status else OutboxStatus.FAILED.value,
        ).inc()

    async def get_stats(self) -> dict[str, Any]:
        return await self.repository.get_stats()

    async def cleanup_old(self, days: int = 7) -> int:
        return await self.repository.cleanup_old(days)
