import logging
from typing import Any

from app.replay.aggregate import AggregateRoot
from app.replay.event_applier import EventApplier

logger = logging.getLogger("chronos.product_aggregate")

SUPPORTED_EVENTS = [
    "PRODUCT_CREATED",
    "PRODUCT_UPDATED",
    "PRODUCT_DELETED",
    "PRODUCT_RESTORED",
]


class ProductAggregate(AggregateRoot):
    def __init__(self, product_id: str = "") -> None:
        super().__init__(aggregate_id=product_id)
        self._applier = EventApplier(self)

    def _apply_event(self, event: dict[str, Any]) -> None:
        self._applier.apply(event)

    def supported_event_types(self) -> list[str]:
        return SUPPORTED_EVENTS
