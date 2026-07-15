import logging
from datetime import datetime
from typing import Any

from app.exceptions import EventValidationError

logger = logging.getLogger("chronos.event_validator")

SUPPORTED_EVENT_TYPES = {"PRODUCT_CREATED", "PRODUCT_UPDATED", "PRODUCT_DELETED"}


class EventValidator:
    def validate(self, event: dict[str, Any]) -> None:
        errors: list[str] = []

        if not event.get("event_id"):
            errors.append("event_id is required and must be non-empty")
        if not event.get("event_type"):
            errors.append("event_type is required and must be non-empty")
        elif event["event_type"] not in SUPPORTED_EVENT_TYPES:
            errors.append(f"Unsupported event_type: {event['event_type']}")
        if not event.get("aggregate_id"):
            errors.append("aggregate_id is required and must be non-empty")
        if not event.get("aggregate_type"):
            errors.append("aggregate_type is required and must be non-empty")
        version = event.get("version")
        if version is None or not isinstance(version, int) or version <= 0:
            errors.append("version must be a positive integer")
        timestamp = event.get("timestamp")
        if not timestamp:
            errors.append("timestamp is required and must be non-empty")
        else:
            try:
                datetime.fromisoformat(timestamp)
            except (ValueError, TypeError):
                errors.append(f"Invalid timestamp format: {timestamp}")
        if "payload" not in event:
            errors.append("payload is required")
        if "metadata" not in event:
            errors.append("metadata is required")

        if errors:
            raise EventValidationError(
                "Event validation failed: " + "; ".join(errors),
                errors=errors,
            )
