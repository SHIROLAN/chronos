from datetime import datetime, timezone

import pytest

from app.exceptions import EventValidationError
from app.validators.event_validator import EventValidator


@pytest.fixture
def validator():
    return EventValidator()


@pytest.fixture
def valid_event():
    return {
        "event_id": "evt-001",
        "event_type": "PRODUCT_CREATED",
        "aggregate_type": "Product",
        "aggregate_id": "PRD-0001",
        "version": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "correlation_id": "corr-001",
        "trace_id": "trace-001",
        "user_id": "system",
        "payload": {"name": "Test"},
        "metadata": {},
    }


def test_valid_event_passes(validator, valid_event):
    validator.validate(valid_event)


def test_missing_event_id(validator, valid_event):
    del valid_event["event_id"]
    with pytest.raises(EventValidationError) as exc:
        validator.validate(valid_event)
    assert "event_id" in str(exc.value)


def test_empty_event_id(validator, valid_event):
    valid_event["event_id"] = ""
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_unsupported_event_type(validator, valid_event):
    valid_event["event_type"] = "UNKNOWN_EVENT"
    with pytest.raises(EventValidationError) as exc:
        validator.validate(valid_event)
    assert "Unsupported" in str(exc.value)


def test_missing_aggregate_id(validator, valid_event):
    del valid_event["aggregate_id"]
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_missing_aggregate_type(validator, valid_event):
    del valid_event["aggregate_type"]
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_zero_version(validator, valid_event):
    valid_event["version"] = 0
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_negative_version(validator, valid_event):
    valid_event["version"] = -1
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_non_int_version(validator, valid_event):
    valid_event["version"] = "one"
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_invalid_timestamp(validator, valid_event):
    valid_event["timestamp"] = "not-a-date"
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_missing_timestamp(validator, valid_event):
    del valid_event["timestamp"]
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_missing_payload(validator, valid_event):
    del valid_event["payload"]
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_missing_metadata(validator, valid_event):
    del valid_event["metadata"]
    with pytest.raises(EventValidationError):
        validator.validate(valid_event)


def test_all_supported_types(validator, valid_event):
    for event_type in ["PRODUCT_CREATED", "PRODUCT_UPDATED", "PRODUCT_DELETED"]:
        valid_event["event_type"] = event_type
        validator.validate(valid_event)
