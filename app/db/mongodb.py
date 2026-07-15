import logging
from typing import Any

from motor.motor_asyncio import (
    AsyncIOMotorClient,
    AsyncIOMotorCollection,
    AsyncIOMotorDatabase,
)

logger = logging.getLogger("chronos.mongodb")


class MongoManager:
    """Manages MongoDB async connections and lifecycle."""

    def __init__(self) -> None:
        self._client: AsyncIOMotorClient[Any] | None = None
        self._database: AsyncIOMotorDatabase[Any] | None = None
        self._database_name: str = ""

    async def connect(
        self, uri: str, database_name: str
    ) -> None:
        """Establish connection to MongoDB."""
        self._client = AsyncIOMotorClient(uri)
        self._database_name = database_name
        self._database = self._client[database_name]
        logger.info(
            "Connected to MongoDB",
            extra={"uri": uri, "database": database_name},
        )

    async def disconnect(self) -> None:
        """Close MongoDB connection."""
        if self._client:
            self._client.close()
            self._client = None
            self._database = None
            logger.info("Disconnected from MongoDB")

    @property
    def client(self) -> AsyncIOMotorClient[Any]:
        if self._client is None:
            raise RuntimeError(
                "MongoDB client is not initialized. "
                "Call connect() first."
            )
        return self._client

    @property
    def database(self) -> AsyncIOMotorDatabase[Any]:
        if self._database is None:
            raise RuntimeError(
                "MongoDB database is not initialized. "
                "Call connect() first."
            )
        return self._database

    @property
    def db_name(self) -> str:
        return self._database_name

    async def ping(self) -> bool:
        """Ping MongoDB to verify connection health."""
        try:
            await self.client.admin.command("ping")
            return True
        except Exception:
            logger.exception("MongoDB ping failed")
            return False

    async def create_indexes(self) -> None:
        """Create required indexes for all collections."""
        if self._database is None:
            raise RuntimeError(
                "Database not initialized. "
                "Call connect() first."
            )

        products: AsyncIOMotorCollection = (
            self._database["products"]
        )
        await products.create_index(
            "product_id", unique=True
        )

        events: AsyncIOMotorCollection = (
            self._database["events"]
        )
        await events.create_index(
            "event_id", unique=True
        )
        await events.create_index("aggregate_id")
        await events.create_index([("timestamp", -1)])
        await events.create_index("event_type")
        await events.create_index("version")
        await events.create_index("correlation_id")

        failed: AsyncIOMotorCollection = (
            self._database["failed_events"]
        )
        await failed.create_index("failed_at")

        snapshots: AsyncIOMotorCollection = (
            self._database["snapshots"]
        )
        await snapshots.create_index("aggregate_id")
        await snapshots.create_index("version")
        await snapshots.create_index("created_at")
        await snapshots.create_index(
            [("aggregate_id", 1), ("version", 1)],
            unique=True,
        )

        logger.info("Database indexes created successfully")


mongo_manager = MongoManager()
