from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestSystemRoutes:
    def test_system_status(self, client):
        response = client.get("/api/v1/system/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("healthy", "degraded")
        assert "services" in data
        assert "api" in data["services"]
        assert "mongodb" in data["services"]
        assert "redis" in data["services"]
        assert "websocket" in data["services"]
        assert "uptime_seconds" in data

    def test_system_metrics(self, client):
        response = client.get("/api/v1/system/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "uptime_seconds" in data
        assert "cache" in data
        assert "websocket" in data
        assert "broadcaster" in data

    def test_active_connections(self, client):
        response = client.get("/api/v1/system/connections")
        assert response.status_code == 200
        data = response.json()
        assert "active_connections" in data
        assert "rooms" in data
        assert "total_connections" in data
        assert "total_messages" in data

    def test_system_status_degraded_when_mongo_down(
        self, mock_mongo_manager, mock_redis_manager
    ):
        mock_mongo_manager.ping = AsyncMock(
            return_value=False
        )
        mock_redis_manager.ping = AsyncMock(
            return_value=True
        )
        with (
            patch(
                "app.db.mongodb.mongo_manager",
                mock_mongo_manager,
            ),
            patch(
                "app.core.dependencies.mongo_manager",
                mock_mongo_manager,
            ),
            patch(
                "app.repositories.snapshot_repository.mongo_manager",
                mock_mongo_manager,
            ),
            patch(
                "app.repositories.replay_repository.mongo_manager",
                mock_mongo_manager,
            ),
            patch(
                "app.repositories.event_repository.mongo_manager",
                mock_mongo_manager,
            ),
            patch(
                "app.repositories.product_repository.mongo_manager",
                mock_mongo_manager,
            ),
            patch(
                "app.db.redis.redis_manager",
                mock_redis_manager,
            ),
            patch(
                "app.core.dependencies.redis_manager",
                mock_redis_manager,
            ),
            patch(
                "app.cache.redis_cache.redis_manager",
                mock_redis_manager,
            ),
            patch(
                "app.repositories.redis_repository.redis_manager",
                mock_redis_manager,
            ),
            patch(
                "app.kafka.producer.KafkaProducerService.connect",
                new_callable=AsyncMock,
            ),
            patch(
                "app.kafka.producer.KafkaProducerService.disconnect",
                new_callable=AsyncMock,
            ),
            patch("app.kafka.producer.AIOKafkaProducer"),
            patch("app.consumer.kafka_consumer.AIOKafkaConsumer"),
            patch(
                "app.workers.consumer_worker.ConsumerWorker.start",
                new_callable=AsyncMock,
            ),
            patch(
                "app.workers.consumer_worker.ConsumerWorker.stop",
                new_callable=AsyncMock,
            ),
            patch(
                "app.consumer.kafka_consumer.KafkaConsumerService.connect",
                new_callable=AsyncMock,
            ),
            patch(
                "app.consumer.kafka_consumer.KafkaConsumerService.disconnect",
                new_callable=AsyncMock,
            ),
            patch(
                "app.consumer.kafka_consumer.KafkaConsumerService.commit",
                new_callable=AsyncMock,
            ),
        ):
            from fastapi.testclient import TestClient

            from app.core.dependencies import (
                get_mongo_manager,
                get_redis_manager,
            )
            from app.main import create_application

            app = create_application()
            app.dependency_overrides[get_mongo_manager] = (
                lambda: mock_mongo_manager
            )
            app.dependency_overrides[get_redis_manager] = (
                lambda: mock_redis_manager
            )
            with TestClient(app) as c:
                resp = c.get("/api/v1/system/status")
                assert resp.status_code == 200
                assert resp.json()["status"] == "degraded"
