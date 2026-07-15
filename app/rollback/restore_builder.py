import logging
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from app.utils.event_factory import EventFactory

logger = logging.getLogger("chronos.restore_builder")


class RestoreBuilder:
    def build_restore_event(
        self,
        aggregate_id: str,
        restored_state: dict[str, Any],
        restored_from_version: int,
        new_version: int,
        reason: str = "Manual rollback",
        correlation_id: str | None = None,
        trace_id: str | None = None,
        user_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Any:
        audit_metadata = {
            "restored_from": restored_from_version,
            "new_version": new_version,
            "timestamp": datetime.now(UTC).isoformat(),
            "reason": reason,
            "correlation_id": correlation_id or str(uuid4()),
            "trace_id": trace_id or str(uuid4()),
            "user_id": user_id or "system",
            **(metadata or {}),
        }

        return EventFactory.create_product_restored(
            aggregate_id=aggregate_id,
            version=new_version,
            restored_from_version=restored_from_version,
            restored_state=restored_state,
            reason=reason,
            correlation_id=correlation_id,
            trace_id=trace_id,
            user_id=user_id,
            metadata=audit_metadata,
        )
