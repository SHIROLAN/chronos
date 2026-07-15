from copy import deepcopy
from typing import Any

from app.events.base import BaseEvent


class ProductCreatedEvent(BaseEvent):
    def __init__(
        self,
        aggregate_id: str,
        version: int,
        product_data: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> None:
        super().__init__(
            event_type="PRODUCT_CREATED",
            aggregate_type="Product",
            aggregate_id=aggregate_id,
            version=version,
            correlation_id=correlation_id,
            user_id=user_id,
            payload=deepcopy(product_data),
        )


class ProductUpdatedEvent(BaseEvent):
    def __init__(
        self,
        aggregate_id: str,
        version: int,
        previous_state: dict[str, Any],
        update_data: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> None:
        super().__init__(
            event_type="PRODUCT_UPDATED",
            aggregate_type="Product",
            aggregate_id=aggregate_id,
            version=version,
            correlation_id=correlation_id,
            user_id=user_id,
            payload={
                "before": deepcopy(previous_state),
                "after": deepcopy(update_data),
            },
        )


class ProductDeletedEvent(BaseEvent):
    def __init__(
        self,
        aggregate_id: str,
        version: int,
        previous_state: dict[str, Any],
        correlation_id: str | None = None,
        user_id: str | None = None,
    ) -> None:
        super().__init__(
            event_type="PRODUCT_DELETED",
            aggregate_type="Product",
            aggregate_id=aggregate_id,
            version=version,
            correlation_id=correlation_id,
            user_id=user_id,
            payload={"before": deepcopy(previous_state)},
        )


class ProductRestoredEvent(BaseEvent):
    def __init__(
        self,
        aggregate_id: str,
        version: int,
        restored_from_version: int,
        restored_state: dict[str, Any],
        reason: str = "Manual rollback",
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            event_type="PRODUCT_RESTORED",
            aggregate_type="Product",
            aggregate_id=aggregate_id,
            version=version,
            correlation_id=correlation_id,
            trace_id=trace_id,
            user_id=user_id,
            payload={
                "restored_from_version": restored_from_version,
                "reason": reason,
                "state": deepcopy(restored_state),
            },
            metadata=metadata or {},
        )
