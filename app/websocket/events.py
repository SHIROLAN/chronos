from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

SEVERITY_LEVELS = ("INFO", "SUCCESS", "WARNING", "ERROR")


@dataclass
class DashboardEvent:
    event_type: str = ""
    aggregate: str = ""
    version: int = 0
    timestamp: str = ""
    severity: str = "INFO"
    metadata: dict[str, Any] = field(default_factory=dict)
    event_id: str = ""
    duration_ms: float = 0.0

    def __post_init__(self) -> None:
        if not self.event_id:
            self.event_id = str(uuid4())
        if not self.timestamp:
            self.timestamp = datetime.now(UTC).isoformat()

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "event_id": self.event_id,
            "type": self.event_type,
            "aggregate": self.aggregate,
            "version": self.version,
            "timestamp": self.timestamp,
            "severity": self.severity,
            "metadata": self.metadata,
        }
        if self.duration_ms:
            result["duration_ms"] = self.duration_ms
        return result


def product_created(
    aggregate_id: str,
    version: int,
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    return DashboardEvent(
        event_type="PRODUCT_CREATED",
        aggregate=aggregate_id,
        version=version,
        severity="INFO",
        metadata=metadata or {},
    )


def product_updated(
    aggregate_id: str,
    version: int,
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    return DashboardEvent(
        event_type="PRODUCT_UPDATED",
        aggregate=aggregate_id,
        version=version,
        severity="INFO",
        metadata=metadata or {},
    )


def product_deleted(
    aggregate_id: str,
    version: int,
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    return DashboardEvent(
        event_type="PRODUCT_DELETED",
        aggregate=aggregate_id,
        version=version,
        severity="WARNING",
        metadata=metadata or {},
    )


def product_replayed(
    aggregate_id: str,
    version: int,
    duration_ms: float = 0.0,
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    return DashboardEvent(
        event_type="PRODUCT_REPLAYED",
        aggregate=aggregate_id,
        version=version,
        severity="INFO",
        duration_ms=duration_ms,
        metadata=metadata or {},
    )


def product_restored(
    aggregate_id: str,
    restored_from: int,
    new_version: int,
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    extra = {"restored_from": restored_from}
    if metadata:
        extra.update(metadata)
    return DashboardEvent(
        event_type="PRODUCT_RESTORED",
        aggregate=aggregate_id,
        version=new_version,
        severity="SUCCESS",
        metadata=extra,
    )


def snapshot_created(
    aggregate_id: str,
    version: int,
    snapshot_size: str = "",
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    extra: dict[str, Any] = {}
    if snapshot_size:
        extra["size"] = snapshot_size
    if metadata:
        extra.update(metadata)
    return DashboardEvent(
        event_type="SNAPSHOT_CREATED",
        aggregate=aggregate_id,
        version=version,
        severity="SUCCESS",
        metadata=extra,
    )


def cache_updated(
    operation: str,
    key: str = "",
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    return DashboardEvent(
        event_type="CACHE_UPDATED",
        aggregate=key,
        severity="INFO",
        metadata=metadata or {"operation": operation},
    )


def consumer_status(
    status: str,
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    return DashboardEvent(
        event_type="CONSUMER_STATUS",
        aggregate="",
        severity="INFO" if status == "connected" else "WARNING",
        metadata=metadata or {"status": status},
    )


def system_status(
    component: str,
    status: str,
    metadata: dict[str, Any] | None = None,
) -> DashboardEvent:
    severity = "INFO"
    if status in ("error", "unavailable"):
        severity = "ERROR"
    elif status in ("degraded", "warning"):
        severity = "WARNING"
    return DashboardEvent(
        event_type="SYSTEM_STATUS",
        aggregate=component,
        severity=severity,
        metadata=metadata or {"status": status},
    )
