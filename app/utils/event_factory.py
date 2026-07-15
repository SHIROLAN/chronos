from typing import Any

from app.events import (
    ProductCreatedEvent,
    ProductDeletedEvent,
    ProductRestoredEvent,
    ProductUpdatedEvent,
)


class EventFactory:
    @staticmethod
    def create_product_created(
        aggregate_id: str,
        version: int,
        product_data: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> ProductCreatedEvent:
        return ProductCreatedEvent(
            aggregate_id=aggregate_id,
            version=version,
            product_data=product_data,
            correlation_id=correlation_id,
            user_id=user_id,
        )

    @staticmethod
    def create_product_updated(
        aggregate_id: str,
        version: int,
        previous_state: dict[str, Any],
        update_data: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> ProductUpdatedEvent:
        return ProductUpdatedEvent(
            aggregate_id=aggregate_id,
            version=version,
            previous_state=previous_state,
            update_data=update_data,
            correlation_id=correlation_id,
            user_id=user_id,
        )

    @staticmethod
    def create_product_deleted(
        aggregate_id: str,
        version: int,
        previous_state: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> ProductDeletedEvent:
        return ProductDeletedEvent(
            aggregate_id=aggregate_id,
            version=version,
            previous_state=previous_state,
            correlation_id=correlation_id,
            user_id=user_id,
        )

    @staticmethod
    def create_product_restored(
        aggregate_id: str,
        version: int,
        restored_from_version: int,
        restored_state: dict[str, Any],
        reason: str = "Manual rollback",
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ProductRestoredEvent:
        return ProductRestoredEvent(
            aggregate_id=aggregate_id,
            version=version,
            restored_from_version=restored_from_version,
            restored_state=restored_state,
            reason=reason,
            correlation_id=correlation_id,
            trace_id=trace_id,
            user_id=user_id,
            metadata=metadata,
        )
