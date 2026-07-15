import asyncio
import json
import logging

from app.kafka.producer import KafkaProducerService
from app.observability.metrics import metrics as prom_metrics
from app.outbox.models import OutboxMessage
from app.outbox.repository import OutboxRepository

logger = logging.getLogger("chronos.outbox_publisher")


class OutboxPublisher:
    def __init__(
        self,
        kafka_producer: KafkaProducerService | None = None,
        repository: OutboxRepository | None = None,
        poll_interval: float = 1.0,
        batch_size: int = 50,
        max_retries: int = 5,
    ) -> None:
        self.kafka_producer = kafka_producer
        self.repository = repository or OutboxRepository()
        self.poll_interval = poll_interval
        self.batch_size = batch_size
        self.max_retries = max_retries
        self._running = False
        self._task: asyncio.Task | None = None
        self._publish_count = 0

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(
            "Outbox publisher started",
            extra={
                "poll_interval": self.poll_interval,
                "batch_size": self.batch_size,
            },
        )

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Outbox publisher stopped")

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await self._publish_pending()
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Error in outbox publisher loop")
            await asyncio.sleep(self.poll_interval)

    async def _publish_pending(self) -> None:
        messages = await self.repository.get_pending(self.batch_size)
        if not messages:
            return

        logger.debug(
            "Processing outbox batch",
            extra={"count": len(messages)},
        )

        for message in messages:
            await self._publish_message(message)

    async def _publish_message(self, message: OutboxMessage) -> None:
        if not self.kafka_producer or not self.kafka_producer.is_connected:
            logger.debug(
                "Kafka not connected, skipping outbox message",
                extra={"message_id": message.id},
            )
            return

        try:
            payload = json.dumps(
                message.payload, default=str
            ).encode("utf-8")
            success = await self.kafka_producer.send_raw(
                message.topic, payload, key=message.partition_key
            )
            if success:
                await self.repository.mark_sent(message.id)
                self._publish_count += 1
                prom_metrics.outbox_publish_success_total.inc()
            else:
                raise RuntimeError("Kafka send_raw returned False")
        except Exception as e:
            logger.exception(
                "Failed to publish outbox message",
                extra={"message_id": message.id},
            )
            await self.repository.mark_failed(
                message.id, str(e), self.max_retries
            )
            prom_metrics.outbox_publish_failures_total.inc()

    @property
    def publish_count(self) -> int:
        return self._publish_count

    @property
    def is_running(self) -> bool:
        return self._running
