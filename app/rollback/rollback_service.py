import logging
from typing import Any

from app.exceptions import (
    InvalidRollbackException,
    ProductNotFoundException,
    RestoreFailedException,
)
from app.kafka.producer import KafkaProducerService
from app.replay.replay_engine import ReplayEngine
from app.rollback.restore_builder import RestoreBuilder
from app.rollback.rollback_engine import RollbackEngine

logger = logging.getLogger("chronos.rollback_service")


class RollbackService:
    def __init__(
        self,
        replay_engine: ReplayEngine,
        restore_builder: RestoreBuilder,
        kafka_producer: KafkaProducerService | None = None,
    ) -> None:
        self._restore = RollbackEngine(
            replay_engine=replay_engine,
            restore_builder=restore_builder,
        )
        self._kafka_producer = kafka_producer

    async def preview_rollback(
        self, aggregate_id: str, target_version: int
    ) -> dict[str, Any]:
        try:
            return await self._restore.dry_run(
                aggregate_id, target_version
            )
        except (InvalidRollbackException, ProductNotFoundException):
            raise

    async def execute_rollback(
        self,
        aggregate_id: str,
        target_version: int,
        reason: str = "Manual rollback",
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        result = await self._restore.rollback_to_version(
            aggregate_id=aggregate_id,
            target_version=target_version,
            reason=reason,
            correlation_id=correlation_id,
            trace_id=trace_id,
            user_id=user_id,
        )

        restore_event = result["restore_event"]
        if self._kafka_producer:
            published = await self._kafka_producer.publish(
                restore_event
            )
            if not published:
                raise RestoreFailedException(
                    aggregate_id,
                    "Failed to publish restore event to Kafka",
                )

        return {
            "aggregate_id": result["aggregate_id"],
            "restored_from_version": result[
                "restored_from_version"
            ],
            "new_version": result["new_version"],
            "restored_state": result["restored_state"],
            "event_published": True,
        }

    async def execute_rollback_timestamp(
        self,
        aggregate_id: str,
        timestamp: str,
        reason: str = "Manual rollback",
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        result = await self._restore.rollback_to_timestamp(
            aggregate_id=aggregate_id,
            timestamp=timestamp,
            reason=reason,
            correlation_id=correlation_id,
            trace_id=trace_id,
            user_id=user_id,
        )

        restore_event = result["restore_event"]
        if self._kafka_producer:
            published = await self._kafka_producer.publish(
                restore_event
            )
            if not published:
                raise RestoreFailedException(
                    aggregate_id,
                    "Failed to publish restore event to Kafka",
                )

        return {
            "aggregate_id": result["aggregate_id"],
            "restored_from_version": result[
                "restored_from_version"
            ],
            "new_version": result["new_version"],
            "restored_state": result["restored_state"],
            "event_published": True,
        }
