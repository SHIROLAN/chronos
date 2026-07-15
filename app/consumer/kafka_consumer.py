import logging
from typing import Any

from aiokafka import AIOKafkaConsumer

from app.kafka.config import KafkaConfig

logger = logging.getLogger("chronos.kafka_consumer")


class KafkaConsumerService:
    def __init__(self, config: KafkaConfig | None = None) -> None:
        self.config = config or KafkaConfig()
        self._consumer: AIOKafkaConsumer | None = None

    async def connect(self, topics: list[str]) -> None:
        self._consumer = AIOKafkaConsumer(
            *topics, **self.config.to_consumer_kwargs()
        )
        await self._consumer.start()
        logger.info("Kafka consumer connected", extra={"topics": topics})

    async def disconnect(self) -> None:
        if self._consumer:
            await self._consumer.stop()
            self._consumer = None
            logger.info("Kafka consumer disconnected")

    async def poll(
        self, timeout_ms: int | None = None
    ) -> dict[Any, Any]:
        if not self._consumer:
            raise RuntimeError("Consumer not connected")
        timeout = timeout_ms or self.config.poll_timeout_ms
        return await self._consumer.getmany(
            timeout_ms=timeout, max_records=self.config.max_poll_records
        )

    async def commit(self) -> None:
        if self._consumer:
            await self._consumer.commit()

    @property
    def is_connected(self) -> bool:
        return self._consumer is not None
