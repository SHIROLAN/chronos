import logging
from datetime import UTC, datetime
from typing import Any

from app.db.mongodb import mongo_manager

logger = logging.getLogger("chronos.dlq")


class DLQPublisher:
    async def publish(
        self,
        event: dict[str, Any],
        reason: str,
        stacktrace: str | None = None,
    ) -> None:
        doc = {
            "event": event,
            "reason": reason,
            "stacktrace": stacktrace,
            "failed_at": datetime.now(UTC).isoformat(),
        }
        try:
            await mongo_manager.database["failed_events"].insert_one(doc)
            logger.info(
                "Event sent to DLQ",
                extra={
                    "event_id": event.get("event_id"),
                    "reason": reason,
                },
            )
        except Exception:
            logger.exception("Failed to publish to DLQ")
