import json
import logging
import sys
import time
from typing import Any


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if hasattr(record, "correlation_id"):
            log_entry["correlation_id"] = record.correlation_id
        elif hasattr(record, "extra_data"):
            cid = record.extra_data.get("correlation_id")
            if cid:
                log_entry["correlation_id"] = cid

        extra_fields = (
            "method",
            "path",
            "status",
            "duration_ms",
            "event",
            "aggregate",
            "event_id",
            "event_type",
            "aggregate_id",
            "version",
            "scope",
            "severity",
            "topic",
            "reason",
            "snapshot_id",
            "operation",
        )
        for field in extra_fields:
            val = getattr(record, field, None)
            if val is not None:
                log_entry[field] = val

        if record.exc_info and record.exc_info[0] is not None:
            log_entry["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(log_entry, default=str)


def setup_logging(log_level: str = "INFO") -> None:
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(numeric_level)
    handler.setFormatter(
        JSONFormatter(datefmt="%Y-%m-%dT%H:%M:%S%z")
    )
    root_logger.addHandler(handler)

    logging.getLogger("uvicorn").setLevel(numeric_level)
    logging.getLogger("uvicorn.error").setLevel(numeric_level)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("motor").setLevel(logging.WARNING)
    logging.getLogger("redis").setLevel(logging.WARNING)

    logger = logging.getLogger("chronos")
    logger.info("Logging initialized", extra={"level": log_level})


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"chronos.{name}")
