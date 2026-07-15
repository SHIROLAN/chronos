import logging
from typing import Any

from app.replay.product_aggregate import ProductAggregate
from app.snapshots.snapshot_serializer import SnapshotSerializer

logger = logging.getLogger("chronos.snapshot_builder")


class SnapshotBuilder:
    def __init__(self, serializer: SnapshotSerializer) -> None:
        self._serializer = serializer

    def build(
        self,
        aggregate_id: str,
        aggregate: ProductAggregate,
        version: int,
        event_count: int,
    ) -> dict[str, Any]:
        state = aggregate.current_state()
        safe_state = self._serializer.to_json_safe(state)
        state_hash = self._serializer.hash_state(state)
        return {
            "snapshot_id": "",
            "aggregate_type": "Product",
            "aggregate_id": aggregate_id,
            "version": version,
            "event_count": event_count,
            "state_hash": state_hash,
            "snapshot_size": len(self._serializer.serialize(state)),
            "state": safe_state,
        }
