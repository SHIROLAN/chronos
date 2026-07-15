import logging
import time
from typing import Any

from app.diff.diff_engine import _compare_states
from app.exceptions import (
    InvalidRollbackException,
    InvalidVersionException,
    ProductNotFoundException,
    RestoreFailedException,
)
from app.replay.replay_engine import ReplayEngine
from app.rollback.restore_builder import RestoreBuilder

logger = logging.getLogger("chronos.rollback_engine")


class RollbackEngine:
    def __init__(
        self,
        replay_engine: ReplayEngine,
        restore_builder: RestoreBuilder,
    ) -> None:
        self._replay = replay_engine
        self._builder = restore_builder

    async def validate_rollback(
        self, aggregate_id: str, target_version: int
    ) -> None:
        if target_version < 1:
            raise InvalidVersionException(
                target_version,
                "Target version must be >= 1",
            )

        current_agg, _ = await self._replay.current_state(aggregate_id)
        current_state = current_agg.current_state()
        if not current_state.get("name") and not current_agg.deleted:
            raise ProductNotFoundException(aggregate_id)

        current_version = current_agg.version
        if target_version >= current_version:
            raise InvalidRollbackException(
                aggregate_id,
                f"Cannot rollback to version {target_version}. "
                f"Current version is {current_version}. "
                "Target must be less than current.",
            )

        target_agg, _ = await self._replay.replay_to_version(
            aggregate_id, target_version
        )
        target_state = target_agg.current_state()
        if not target_state.get("name") and not target_agg.deleted:
            raise InvalidRollbackException(
                aggregate_id,
                f"Target version {target_version} "
                "does not contain a valid state",
            )

    async def dry_run(
        self, aggregate_id: str, target_version: int
    ) -> dict[str, Any]:
        await self.validate_rollback(
            aggregate_id, target_version
        )

        current_agg, _ = await self._replay.current_state(aggregate_id)
        current_state = current_agg.current_state()

        target_agg, _ = await self._replay.replay_to_version(
            aggregate_id, target_version
        )
        target_state = target_agg.current_state()

        changes = _compare_states(current_state, target_state)
        return {
            "aggregate_id": aggregate_id,
            "target_version": target_version,
            "current_version": current_agg.version,
            "changes": changes,
            "can_restore": True,
            "warnings": [],
        }

    async def rollback_to_version(
        self,
        aggregate_id: str,
        target_version: int,
        reason: str = "Manual rollback",
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        start = time.monotonic()
        logger.info(
            "ROLLBACK_STARTED",
            extra={
                "aggregate": aggregate_id,
                "target_version": target_version,
            },
        )
        try:
            await self.validate_rollback(
                aggregate_id, target_version
            )

            target_agg, _ = await self._replay.replay_to_version(
                aggregate_id, target_version
            )
            restored_state = target_agg.current_state()

            current_agg, _ = await self._replay.current_state(
                aggregate_id
            )
            new_version = current_agg.version + 1

            restore_event = self._builder.build_restore_event(
                aggregate_id=aggregate_id,
                restored_state=restored_state,
                restored_from_version=target_version,
                new_version=new_version,
                reason=reason,
                correlation_id=correlation_id,
                trace_id=trace_id,
                user_id=user_id,
                metadata={
                    "action": "rollback",
                    "rollback_type": "version",
                },
            )

            duration_ms = round(
                (time.monotonic() - start) * 1000, 2
            )
            logger.info(
                "ROLLBACK_COMPLETED",
                extra={
                    "aggregate": aggregate_id,
                    "target_version": target_version,
                    "new_version": new_version,
                    "duration_ms": duration_ms,
                },
            )
            return {
                "aggregate_id": aggregate_id,
                "restored_from_version": target_version,
                "new_version": new_version,
                "restore_event": restore_event,
                "restored_state": restored_state,
            }
        except (
            InvalidVersionException,
            InvalidRollbackException,
            ProductNotFoundException,
        ):
            raise
        except Exception as exc:
            logger.exception("ROLLBACK_FAILED", extra={
                "aggregate": aggregate_id,
                "reason": str(exc),
            })
            raise RestoreFailedException(
                aggregate_id,
                str(exc),
            ) from exc

    async def rollback_to_timestamp(
        self,
        aggregate_id: str,
        timestamp: str,
        reason: str = "Manual rollback",
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        target_agg, _ = await self._replay.replay_to_timestamp(
            aggregate_id, timestamp
        )
        target_version = target_agg.version
        if target_version == 0:
            raise InvalidRollbackException(
                aggregate_id,
                f"No events found before timestamp {timestamp}",
            )
        return await self.rollback_to_version(
            aggregate_id,
            target_version,
            reason=reason,
            correlation_id=correlation_id,
            trace_id=trace_id,
            user_id=user_id,
        )
