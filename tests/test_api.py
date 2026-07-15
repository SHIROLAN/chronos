from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.dependencies import get_product_service
from app.models.product import Product


@pytest.fixture
def mock_service():
    svc = MagicMock()
    svc.create_product = AsyncMock(
        return_value=Product(
            product_id="PRD-0001", name="Widget", price=29.99, stock=100, version=1
        )
    )
    svc.get_product = AsyncMock(
        return_value=Product(
            product_id="PRD-0001", name="Widget", price=29.99, stock=100, version=1
        )
    )
    svc.get_products = AsyncMock(
        return_value=[
            Product(
                product_id="PRD-0001",
                name="Widget",
                price=29.99,
                stock=100,
                version=1,
            )
        ]
    )
    svc.update_product = AsyncMock(
        return_value=Product(
            product_id="PRD-0001", name="Updated", price=29.99, stock=100, version=2
        )
    )
    svc.delete_product = AsyncMock(
        return_value=Product(
            product_id="PRD-0001",
            name="Widget",
            price=29.99,
            stock=100,
            version=2,
        )
    )
    return svc


class TestProductAPI:
    def test_create_product(self, client, mock_service):
        client.app.dependency_overrides[get_product_service] = lambda: mock_service
        response = client.post(
            "/api/v1/products",
            json={"name": "Widget", "price": 29.99},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["product_id"] == "PRD-0001"
        assert data["name"] == "Widget"

    def test_list_products(self, client, mock_service):
        client.app.dependency_overrides[get_product_service] = lambda: mock_service
        response = client.get("/api/v1/products")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    def test_get_product(self, client, mock_service):
        client.app.dependency_overrides[get_product_service] = lambda: mock_service
        response = client.get("/api/v1/products/PRD-0001")
        assert response.status_code == 200
        assert response.json()["product_id"] == "PRD-0001"

    def test_get_product_not_found(self, client, mock_service):
        from app.exceptions import ProductNotFoundException
        mock_service.get_product.side_effect = ProductNotFoundException("PRD-9999")
        client.app.dependency_overrides[get_product_service] = lambda: mock_service
        response = client.get("/api/v1/products/PRD-9999")
        assert response.status_code == 404

    def test_update_product(self, client, mock_service):
        client.app.dependency_overrides[get_product_service] = lambda: mock_service
        response = client.patch(
            "/api/v1/products/PRD-0001", json={"name": "Updated"}
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Updated"

    def test_delete_product(self, client, mock_service):
        client.app.dependency_overrides[get_product_service] = lambda: mock_service
        response = client.delete("/api/v1/products/PRD-0001")
        assert response.status_code == 200
        assert response.json()["product_id"] == "PRD-0001"

    def test_health_check(self, client):
        response = client.get("/api/v1/health")
        assert response.status_code == 200

    def test_root_endpoint(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["message"] == "Chronos API is running"
