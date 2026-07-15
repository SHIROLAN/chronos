import logging
from typing import Any

from app.exceptions import ProductNotFoundException
from app.kafka.producer import KafkaProducerService
from app.models.product import Product
from app.observability.metrics import metrics as prom_metrics
from app.outbox.service import OutboxService
from app.repositories.product_repository import ProductRepository
from app.utils.event_factory import EventFactory

logger = logging.getLogger("chronos.product_service")


class ProductService:
    def __init__(
        self,
        repository: ProductRepository | None = None,
        kafka_producer: KafkaProducerService | None = None,
        outbox_service: OutboxService | None = None,
    ) -> None:
        self.repository = repository or ProductRepository()
        self.kafka_producer = kafka_producer
        self.outbox_service = outbox_service

    async def create_product(
        self,
        product_data: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> Product:
        product_id = await self.repository.next_product_id()
        product = Product(
            product_id=product_id,
            name=product_data["name"],
            description=product_data.get("description", ""),
            price=product_data["price"],
            stock=product_data.get("stock", 0),
            category=product_data.get("category", ""),
        )
        created = await self.repository.create(product)
        prom_metrics.products_created_total.inc()
        event = EventFactory.create_product_created(
            aggregate_id=product_id,
            version=1,
            product_data=product_data,
            correlation_id=correlation_id,
            user_id=user_id,
        )
        await self._publish_event(event, correlation_id, user_id)
        return created

    async def get_product(self, product_id: str) -> Product:
        product = await self.repository.get_by_id(product_id)
        if not product:
            raise ProductNotFoundException(product_id)
        return product

    async def get_products(
        self, filters: dict[str, Any] | None = None
    ) -> list[Product]:
        return await self.repository.get_all(filters)

    async def update_product(
        self,
        product_id: str,
        update_data: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> Product:
        product = await self.repository.get_by_id(product_id)
        if not product:
            raise ProductNotFoundException(product_id)

        previous_state = {
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "stock": product.stock,
            "category": product.category,
            "status": product.status,
        }

        updated = await self.repository.update(product_id, update_data)
        if not updated:
            raise ProductNotFoundException(product_id)
        prom_metrics.products_updated_total.inc()

        event = EventFactory.create_product_updated(
            aggregate_id=product_id,
            version=updated.version,
            previous_state=previous_state,
            update_data=update_data,
            correlation_id=correlation_id,
            user_id=user_id,
        )
        await self._publish_event(event, correlation_id, user_id)
        return updated

    async def delete_product(
        self,
        product_id: str,
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> Product:
        product = await self.repository.get_by_id(product_id)
        if not product:
            raise ProductNotFoundException(product_id)

        previous_state = {
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "stock": product.stock,
            "category": product.category,
            "status": product.status,
        }

        deleted = await self.repository.soft_delete(product_id)
        if not deleted:
            raise ProductNotFoundException(product_id)
        prom_metrics.products_deleted_total.inc()

        event = EventFactory.create_product_deleted(
            aggregate_id=product_id,
            version=deleted.version,
            previous_state=previous_state,
            correlation_id=correlation_id,
            user_id=user_id,
        )
        await self._publish_event(event, correlation_id, user_id)
        return deleted

    async def _publish_event(
        self,
        event: Any,
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> None:
        if self.outbox_service:
            try:
                await self.outbox_service.store_event(
                    event,
                    correlation_id=correlation_id,
                    user_id=user_id,
                )
                return
            except Exception:
                logger.exception(
                    f"Failed to store event in outbox {event.event_id}, falling back to direct publish"
                )

        if self.kafka_producer:
            try:
                await self.kafka_producer.publish(event)
            except Exception:
                logger.exception(
                    f"Failed to publish event {event.event_id}"
                )
