from unittest.mock import AsyncMock, MagicMock

import pytest

from app.exceptions import ProductNotFoundException
from app.models.product import Product
from app.services.product_service import ProductService


@pytest.fixture
def mock_repo():
    repo = MagicMock()
    repo.create = AsyncMock()
    repo.get_by_id = AsyncMock()
    repo.get_all = AsyncMock()
    repo.update = AsyncMock()
    repo.soft_delete = AsyncMock()
    repo.next_product_id = AsyncMock(return_value="PRD-0001")
    return repo


@pytest.fixture
def mock_producer():
    producer = AsyncMock()
    producer.publish = AsyncMock(return_value=True)
    return producer


@pytest.fixture
def service(mock_repo, mock_producer):
    return ProductService(repository=mock_repo, kafka_producer=mock_producer)


@pytest.mark.asyncio
async def test_create_product(service, mock_repo, mock_producer):
    mock_repo.create.return_value = Product(
        product_id="PRD-0001", name="Widget", price=10.0
    )

    result = await service.create_product(
        {"name": "Widget", "price": 10.0, "description": "", "stock": 0, "category": ""}
    )
    assert result.product_id == "PRD-0001"
    mock_repo.create.assert_awaited_once()
    mock_producer.publish.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_product_found(service, mock_repo):
    mock_repo.get_by_id.return_value = Product(
        product_id="PRD-0001", name="Widget", price=10.0
    )
    result = await service.get_product("PRD-0001")
    assert result.name == "Widget"


@pytest.mark.asyncio
async def test_get_product_not_found(service, mock_repo):
    mock_repo.get_by_id.return_value = None
    with pytest.raises(ProductNotFoundException):
        await service.get_product("PRD-9999")


@pytest.mark.asyncio
async def test_update_product(service, mock_repo, mock_producer):
    mock_repo.get_by_id.return_value = Product(
        product_id="PRD-0001", name="Old", price=10.0, stock=5
    )
    mock_repo.update.return_value = Product(
        product_id="PRD-0001", name="New", price=20.0, version=2
    )

    result = await service.update_product("PRD-0001", {"price": 20.0})
    assert result.version == 2
    mock_producer.publish.assert_awaited_once()


@pytest.mark.asyncio
async def test_delete_product(service, mock_repo, mock_producer):
    mock_repo.get_by_id.return_value = Product(
        product_id="PRD-0001", name="Widget", price=10.0
    )
    mock_repo.soft_delete.return_value = Product(
        product_id="PRD-0001", name="Widget", version=2
    )

    result = await service.delete_product("PRD-0001")
    assert result.version == 2
    mock_producer.publish.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_products_calls_repo(service, mock_repo):
    mock_repo.get_all.return_value = [
        Product(product_id="PRD-0001", name="A"),
        Product(product_id="PRD-0002", name="B"),
    ]
    results = await service.get_products({"category": "electronics"})
    assert len(results) == 2
    mock_repo.get_all.assert_awaited_once_with({"category": "electronics"})


@pytest.mark.asyncio
async def test_create_product_without_producer():
    mock_repo = MagicMock()
    mock_repo.create = AsyncMock(
        return_value=Product(product_id="PRD-0001", name="Test")
    )
    mock_repo.next_product_id = AsyncMock(return_value="PRD-0001")
    service = ProductService(repository=mock_repo, kafka_producer=None)
    result = await service.create_product({"name": "Test", "price": 1.0})
    assert result.product_id == "PRD-0001"
