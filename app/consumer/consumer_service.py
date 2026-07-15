import json
import logging
from collections.abc import Callable
from typing import Any

from app.consumer.kafka_consumer import KafkaConsumerService
from app.observability.instrumentation import instrument_kafka_consume
from app.observability.metrics import metrics as prom_metrics

logger = logging.getLogger("chronos.consumer_service")

EventHandler = Callable[[dict[str, Any], int, int], bool]


class ConsumerService:
    def __init__(
        self,
        kafka_consumer: KafkaConsumerService,
        topics: list[str],
        event_handler: EventHandler,
    ) -> None:
        self.kafka_consumer = kafka_consumer
        self.topics = topics
        self.event_handler = event_handler

    async def start(self) -> None:
        await self.kafka_consumer.connect(self.topics)
        logger.info("Consumer service started", extra={"topics": self.topics})

    async def stop(self) -> None:
        try:
            await self.kafka_consumer.commit()
        except Exception:
            logger.exception("Error committing offsets during shutdown")
        await self.kafka_consumer.disconnect()
        logger.info("Consumer service stopped")

    async def process_one(self, timeout_ms: int | None = None) -> int:
        messages = await self.kafka_consumer.poll(timeout_ms)
        processed = 0
        for topic_partition, records in messages.items():
            for record in records:
                try:
                    event = json.loads(record.value.decode("utf-8"))
                    event_type = event.get("event_type", "unknown")
                    topic = topic_partition.topic if hasattr(topic_partition, "topic") else str(topic_partition)
                    with instrument_kafka_consume(topic, event_type):
                        success = await self.event_handler(
                            event, record.partition, record.offset
                        )
                    if success:
                        processed += 1
                except Exception:
                    logger.exception(
                        "Error processing message",
                        extra={"partition": record.partition, "offset": record.offset},
                    )
        if messages:
            try:
                await self.kafka_consumer.commit()
            except Exception:
                logger.exception("Error committing offsets")
        return processed
