from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.dependencies import get_event_repository


@pytest.fixture
def mock_event_repo():
    repo = MagicMock()
    repo.get_events = AsyncMock(
        return_value={
            "items": [
                {
                    "_id": "abc",
                    "event_id": "evt-001",
                    "event_type": "PRODUCT_CREATED",
                    "aggregate_id": "PRD-001",
                    "version": 1,
                }
            ],
            "total": 1,
            "page": 1,
            "limit": 20,
            "pages": 1,
        }
    )
    repo.get_event = AsyncMock(
        return_value={
            "_id": "abc",
            "event_id": "evt-001",
            "event_type": "PRODUCT_CREATED",
            "aggregate_id": "PRD-001",
            "version": 1,
        }
    )
    repo.get_events_by_aggregate = AsyncMock(
        return_value=[
            {
                "_id": "1",
                "event_id": "evt-001",
                "event_type": "PRODUCT_CREATED",
                "aggregate_id": "PRD-001",
                "version": 1,
            },
            {
                "_id": "2",
                "event_id": "evt-002",
                "event_type": "PRODUCT_UPDATED",
                "aggregate_id": "PRD-001",
                "version": 2,
            },
        ]
    )
    return repo


class TestAuditAPI:
    def test_list_events(self, client, mock_event_repo):
        client.app.dependency_overrides[get_event_repository] = lambda: mock_event_repo
        response = client.get("/api/v1/events")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["event_type"] == "PRODUCT_CREATED"

    def test_list_events_with_filters(self, client, mock_event_repo):
        client.app.dependency_overrides[get_event_repository] = lambda: mock_event_repo
        response = client.get(
            "/api/v1/events?event_type=PRODUCT_CREATED&aggregate_id=PRD-001"
        )
        assert response.status_code == 200

    def test_list_events_pagination(self, client, mock_event_repo):
        client.app.dependency_overrides[get_event_repository] = lambda: mock_event_repo
        response = client.get("/api/v1/events?page=1&limit=10")
        assert response.status_code == 200
        assert response.json()["page"] == 1

    def test_get_event_by_id(self, client, mock_event_repo):
        client.app.dependency_overrides[get_event_repository] = lambda: mock_event_repo
        response = client.get("/api/v1/events/evt-001")
        assert response.status_code == 200
        assert response.json()["event_id"] == "evt-001"

    def test_get_event_not_found(self, client, mock_event_repo):
        mock_event_repo.get_event.return_value = None
        client.app.dependency_overrides[get_event_repository] = lambda: mock_event_repo
        response = client.get("/api/v1/events/evt-999")
        assert response.status_code == 404

    def test_get_product_events(self, client, mock_event_repo):
        client.app.dependency_overrides[get_event_repository] = lambda: mock_event_repo
        response = client.get("/api/v1/events/product/PRD-001")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["version"] == 1
        assert data[1]["version"] == 2

    def test_event_order_by_version(self, client, mock_event_repo):
        client.app.dependency_overrides[get_event_repository] = lambda: mock_event_repo
        response = client.get("/api/v1/events/product/PRD-001")
        data = response.json()
        versions = [e["version"] for e in data]
        assert versions == sorted(versions), "Events should be in chronological order"
