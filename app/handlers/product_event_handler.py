import logging
from typing import Any

from app.dlq.dlq_publisher import DLQPublisher
from app.exceptions import EventValidationError
from app.observability.metrics import metrics as prom_metrics
from app.repositories.event_repository import EventRepository
from app.retry.retry_policy import RetryPolicy
from app.validators.event_validator import EventValidator

logger = logging.getLogger("chronos.product_event_handler")


class ProductEventHandler:
    def __init__(
        self,
        event_repository: EventRepository | None = None,
        event_validator: EventValidator | None = None,
        dlq_publisher: DLQPublisher | None = None,
        retry_policy: RetryPolicy | None = None,
    ) -> None:
        self.event_repository = event_repository or EventRepository()
        self.event_validator = event_validator or EventValidator()
        self.dlq_publisher = dlq_publisher or DLQPublisher()
        self.retry_policy = retry_policy or RetryPolicy()

    async def handle(
        self, event: dict[str, Any], partition: int, offset: int
    ) -> bool:
        event_id = event.get("event_id", "unknown")
        event_type = event.get("event_type", "unknown")

        try:
            self.event_validator.validate(event)
        except EventValidationError as e:
            await self.dlq_publisher.publish(event, reason=str(e), stacktrace=str(e.details))
            prom_metrics.kafka_dlq_total.labels(
                topic="product-events", reason="ValidationError",
            ).inc()
            logger.error(
                "EVENT_FAILED MovedToDLQ=true Reason=ValidationError",
                extra={"event_id": event_id},
            )
            return False

        if await self.event_repository.exists(event_id):
            logger.info(
                "EVENT_SKIPPED Reason=Duplicate",
                extra={"event_id": event_id},
            )
            return True

        try:
            success = await self.retry_policy.execute(
                self.event_repository.save_event, event, partition, offset
            )
            if not success:
                raise RuntimeError("save_event returned False")

            prom_metrics.events_total.labels(event_type=event_type).inc()

            latency = self._compute_latency(event)
            logger.info(
                "EVENT_CONSUMED",
                extra={
                    "event_id": event_id,
                    "aggregate_id": event.get("aggregate_id"),
                    "version": event.get("version"),
                    "partition": partition,
                    "offset": offset,
                    "duration_ms": latency,
                },
            )
            return True
        except Exception as e:
            await self.dlq_publisher.publish(
                event,
                reason=f"Persistence failed after retries: {e}",
                stacktrace=str(e),
            )
            prom_metrics.kafka_dlq_total.labels(
                topic="product-events", reason="PersistenceError",
            ).inc()
            logger.error(
                "EVENT_FAILED MovedToDLQ=true Reason=PersistenceError",
                extra={"event_id": event_id},
            )
            return False

    def _compute_latency(self, event: dict[str, Any]) -> int:
        try:
            from datetime import datetime

            ts = event.get("timestamp")
            if ts:
                created = datetime.fromisoformat(ts)
                now = datetime.now(created.tzinfo if created.tzinfo else None)
                return int((now - created).total_seconds() * 1000)
        except Exception:
            pass
        return 0
