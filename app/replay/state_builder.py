from typing import Any

from app.replay.product_aggregate import ProductAggregate


class StateBuilder:
    def build(
        self,
        aggregate_id: str,
        events: list[dict[str, Any]],
        up_to_version: int | None = None,
    ) -> ProductAggregate:
        aggregate = ProductAggregate(product_id=aggregate_id)
        filtered = events
        if up_to_version is not None:
            filtered = [e for e in events if e.get("version", 0) <= up_to_version]
        aggregate.replay(filtered)
        return aggregate

    def build_until_timestamp(
        self,
        aggregate_id: str,
        events: list[dict[str, Any]],
        timestamp: str,
    ) -> ProductAggregate:
        aggregate = ProductAggregate(product_id=aggregate_id)
        filtered: list[dict[str, Any]] = []
        for event in sorted(events, key=lambda e: e.get("version", 0)):
            event_ts = event.get("timestamp", "")
            if isinstance(event_ts, str) and event_ts <= timestamp:
                filtered.append(event)
            else:
                break
        aggregate.replay(filtered)
        return aggregate
