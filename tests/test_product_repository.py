from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.product import Product
from app.repositories.product_repository import ProductRepository


@pytest.fixture
def repo():
    return ProductRepository()


@pytest.fixture
def mock_collection():
    return MagicMock()


@pytest.fixture
def mock_cursor():
    cursor = MagicMock()
    cursor.sort.return_value = cursor
    cursor.__aiter__.return_value = iter([])
    return cursor


@pytest.mark.asyncio
async def test_next_product_id(repo, mock_collection):
    mock_db = MagicMock()
    mock_db["metadata"].find_one_and_update = AsyncMock(return_value={"sequence": 5})
    mock_db["products"] = mock_collection

    with patch("app.repositories.product_repository.mongo_manager") as mm:
        mm.database = mock_db
        pid = await repo.next_product_id()
        assert pid == "PRD-0005"


@pytest.mark.asyncio
async def test_create_product(repo, mock_collection):
    repo._collection = mock_collection
    mock_collection.insert_one = AsyncMock()

    product = Product(product_id="PRD-0001", name="Test", price=10.0, stock=5)
    result = await repo.create(product)
    assert result.product_id == "PRD-0001"
    assert result.version == 1
    mock_collection.insert_one.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_by_id_found(repo, mock_collection):
    repo._collection = mock_collection
    mock_collection.find_one = AsyncMock(
        return_value={
            "product_id": "PRD-0001",
            "name": "Test",
            "description": "",
            "price": 10.0,
            "stock": 5,
            "category": "",
            "status": "active",
            "version": 1,
        }
    )
    product = await repo.get_by_id("PRD-0001")
    assert product is not None
    assert product.name == "Test"


@pytest.mark.asyncio
async def test_get_by_id_not_found(repo, mock_collection):
    repo._collection = mock_collection
    mock_collection.find_one = AsyncMock(return_value=None)
    product = await repo.get_by_id("PRD-9999")
    assert product is None


@pytest.mark.asyncio
async def test_update_increments_version(repo, mock_collection):
    repo._collection = mock_collection
    mock_collection.find_one_and_update = AsyncMock(
        return_value={
            "product_id": "PRD-0001",
            "name": "Updated",
            "version": 2,
            "status": "active",
        }
    )
    product = await repo.update("PRD-0001", {"name": "Updated"})
    assert product is not None
    assert product.version == 2
    assert product.name == "Updated"


@pytest.mark.asyncio
async def test_soft_delete(repo, mock_collection):
    repo._collection = mock_collection
    mock_collection.find_one_and_update = AsyncMock(
        return_value={
            "product_id": "PRD-0001",
            "name": "Test",
            "version": 2,
            "deleted_at": "2024-01-01T00:00:00",
        }
    )
    product = await repo.soft_delete("PRD-0001")
    assert product is not None
    assert product.version == 2


@pytest.mark.asyncio
async def test_exists(repo, mock_collection):
    repo._collection = mock_collection
    mock_collection.count_documents = AsyncMock(return_value=1)
    assert await repo.exists("PRD-0001") is True


@pytest.mark.asyncio
async def test_get_all_with_filters(repo, mock_collection, mock_cursor):
    repo._collection = mock_collection
    mock_cursor.__aiter__.return_value = iter([
        {"product_id": "PRD-0001", "name": "A", "version": 1, "status": "active"}
    ])
    mock_collection.find.return_value = mock_cursor

    results = await repo.get_all({"category": "electronics"})
    assert len(results) == 1
    assert results[0].product_id == "PRD-0001"
