import json
import logging

from aiokafka import AIOKafkaProducer

from app.events.base import BaseEvent
from app.kafka.config import KafkaConfig
from app.kafka.topics import TOPIC_PRODUCT_EVENTS
from app.observability.instrumentation import instrument_kafka_publish

logger = logging.getLogger("chronos.kafka_producer")


class KafkaProducerService:
    def __init__(self, config: KafkaConfig | None = None) -> None:
        self.config = config or KafkaConfig()
        self._producer: AIOKafkaProducer | None = None

    async def connect(self) -> None:
        self._producer = AIOKafkaProducer(**self.config.to_producer_kwargs())
        await self._producer.start()
        logger.info("Kafka producer connected", extra={"bootstrap_servers": self.config.bootstrap_servers})

    async def disconnect(self) -> None:
        if self._producer:
            await self._producer.stop()
            self._producer = None
            logger.info("Kafka producer disconnected")

    async def publish(self, event: BaseEvent, topic: str = TOPIC_PRODUCT_EVENTS) -> bool:
        if not self._producer:
            logger.error("Kafka producer not connected")
            return False
        try:
            with instrument_kafka_publish(topic, event.event_type):
                payload = json.dumps(event.to_dict(), default=str).encode("utf-8")
                await self._producer.send_and_wait(topic, payload)
            logger.info(
                "Event published",
                extra={
                    "event_id": event.event_id,
                    "event_type": event.event_type,
                    "aggregate_id": event.aggregate_id,
                    "topic": topic,
                },
            )
            return True
        except Exception:
            logger.exception(f"Failed to publish event {event.event_id}")
            return False

    async def send_raw(
        self, topic: str, value: bytes, key: str | None = None
    ) -> bool:
        if not self._producer:
            logger.error("Kafka producer not connected")
            return False
        try:
            await self._producer.send_and_wait(topic, value)
            return True
        except Exception:
            logger.exception(
                "Failed to send raw message",
                extra={"topic": topic},
            )
            return False

    @property
    def is_connected(self) -> bool:
        return self._producer is not None
