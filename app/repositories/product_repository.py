import logging
from datetime import UTC, datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo import ReturnDocument

from app.db.mongodb import mongo_manager
from app.models.product import Product

logger = logging.getLogger("chronos.product_repository")


class ProductRepository:
    def __init__(self) -> None:
        self._collection: AsyncIOMotorCollection | None = None

    @property
    def collection(self) -> AsyncIOMotorCollection:
        if self._collection is None:
            self._collection = mongo_manager.database["products"]
        return self._collection

    async def create(self, product: Product) -> Product:
        now = datetime.now(UTC)
        doc = {
            "product_id": product.product_id,
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "stock": product.stock,
            "category": product.category,
            "status": "active",
            "version": 1,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
        }
        await self.collection.insert_one(doc)
        return self._doc_to_product(doc)

    async def get_by_id(self, product_id: str) -> Product | None:
        doc = await self.collection.find_one(
            {"product_id": product_id, "deleted_at": None}
        )
        return self._doc_to_product(doc) if doc else None

    async def get_by_id_including_deleted(self, product_id: str) -> Product | None:
        doc = await self.collection.find_one({"product_id": product_id})
        return self._doc_to_product(doc) if doc else None

    async def get_all(self, filters: dict[str, Any] | None = None) -> list[Product]:
        query: dict[str, Any] = {"deleted_at": None}
        if filters:
            if filters.get("category"):
                query["category"] = filters["category"]
            if filters.get("status"):
                query["status"] = filters["status"]
            price_filter: dict[str, Any] = {}
            if filters.get("min_price") is not None:
                price_filter["$gte"] = filters["min_price"]
            if filters.get("max_price") is not None:
                price_filter["$lte"] = filters["max_price"]
            if price_filter:
                query["price"] = price_filter
            search = filters.get("search")
            if search:
                query["$or"] = [
                    {"name": {"$regex": search, "$options": "i"}},
                    {"description": {"$regex": search, "$options": "i"}},
                ]
        cursor = self.collection.find(query).sort("created_at", -1)
        return [self._doc_to_product(d) async for d in cursor]

    async def update(self, product_id: str, data: dict[str, Any]) -> Product | None:
        data["updated_at"] = datetime.now(UTC)
        doc = await self.collection.find_one_and_update(
            {"product_id": product_id, "deleted_at": None},
            {"$set": data, "$inc": {"version": 1}},
            return_document=ReturnDocument.AFTER,
        )
        return self._doc_to_product(doc) if doc else None

    async def soft_delete(self, product_id: str) -> Product | None:
        doc = await self.collection.find_one_and_update(
            {"product_id": product_id, "deleted_at": None},
            {
                "$set": {"deleted_at": datetime.now(UTC)},
                "$inc": {"version": 1},
            },
            return_document=ReturnDocument.AFTER,
        )
        return self._doc_to_product(doc) if doc else None

    async def exists(self, product_id: str) -> bool:
        count = await self.collection.count_documents(
            {"product_id": product_id, "deleted_at": None}
        )
        return count > 0

    async def next_product_id(self) -> str:
        counter = await mongo_manager.database["metadata"].find_one_and_update(
            {"_id": "product_id_counter"},
            {"$inc": {"sequence": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        return f"PRD-{counter['sequence']:04d}"

    def _doc_to_product(self, doc: dict[str, Any]) -> Product:
        return Product(
            product_id=doc.get("product_id", ""),
            name=doc.get("name", ""),
            description=doc.get("description", ""),
            price=doc.get("price", 0.0),
            stock=doc.get("stock", 0),
            category=doc.get("category", ""),
            status=doc.get("status", "active"),
            version=doc.get("version", 1),
            created_at=doc.get("created_at"),
            updated_at=doc.get("updated_at"),
            deleted_at=doc.get("deleted_at"),
        )
