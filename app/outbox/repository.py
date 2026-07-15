import logging
from datetime import UTC, datetime
from typing import Any

from pymongo import ReturnDocument

from app.db.mongodb import mongo_manager
from app.outbox.models import OutboxMessage, OutboxStatus

logger = logging.getLogger("chronos.outbox")

COLLECTION = "outbox_messages"


class OutboxRepository:
    async def save(self, message: OutboxMessage) -> str:
        await mongo_manager.database[COLLECTION].insert_one(
            message.model_dump()
        )
        logger.info(
            "Outbox message saved",
            extra={"message_id": message.id, "event_type": message.event_type},
        )
        return message.id

    async def get_pending(self, limit: int = 100) -> list[OutboxMessage]:
        cursor = (
            mongo_manager.database[COLLECTION]
            .find({"status": OutboxStatus.PENDING})
            .sort("created_at", 1)
            .limit(limit)
        )
        docs = await cursor.to_list(length=limit)
        return [OutboxMessage(**doc) for doc in docs]

    async def mark_sent(self, message_id: str) -> None:
        now = datetime.now(UTC).isoformat()
        await mongo_manager.database[COLLECTION].update_one(
            {"id": message_id},
            {
                "$set": {
                    "status": OutboxStatus.SENT,
                    "sent_at": now,
                }
            },
        )

    async def mark_failed(
        self, message_id: str, error: str, max_attempts: int = 5
    ) -> OutboxStatus:
        result = await mongo_manager.database[COLLECTION].find_one_and_update(
            {"id": message_id},
            {
                "$set": {"last_error": error},
                "$inc": {"attempts": 1},
            },
            return_document=ReturnDocument.AFTER,
        )
        if result is None:
            return OutboxStatus.FAILED
        attempts = result.get("attempts", 1)
        new_status = (
            OutboxStatus.FAILED if attempts >= max_attempts else OutboxStatus.PENDING
        )
        await mongo_manager.database[COLLECTION].update_one(
            {"id": message_id},
            {"$set": {"status": new_status}},
        )
        return new_status

    async def get_stats(self) -> dict[str, Any]:
        pipeline = [
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        ]
        cursor = mongo_manager.database[COLLECTION].aggregate(pipeline)
        results = await cursor.to_list(length=10)
        stats: dict[str, Any] = {
            "pending": 0,
            "sent": 0,
            "failed": 0,
            "total": 0,
        }
        for doc in results:
            status = doc["_id"]
            count = doc["count"]
            stats[status.lower()] = count
            stats["total"] += count
        return stats

    async def cleanup_old(self, days: int = 7) -> int:
        from datetime import timedelta

        cutoff = datetime.now(UTC) - timedelta(days=days)
        result = await mongo_manager.database[COLLECTION].delete_many(
            {
                "status": OutboxStatus.SENT,
                "sent_at": {"$lt": cutoff.isoformat()},
            }
        )
        return result.deleted_count

    async def create_indexes(self) -> None:
        await mongo_manager.database[COLLECTION].create_index(
            "id", unique=True
        )
        await mongo_manager.database[COLLECTION].create_index(
            "status"
        )
        await mongo_manager.database[COLLECTION].create_index(
            "created_at"
        )
        await mongo_manager.database[COLLECTION].create_index(
            [("status", 1), ("created_at", 1)]
        )
