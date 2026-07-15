from datetime import datetime

from app.events import (
    BaseEvent,
    ProductCreatedEvent,
    ProductDeletedEvent,
    ProductUpdatedEvent,
)


def test_base_event_defaults():
    event = BaseEvent(event_id="test-id", event_type="TEST")
    assert event.event_id == "test-id"
    assert event.event_type == "TEST"
    assert event.aggregate_type == "Product"
    assert event.version == 1
    assert event.user_id == "system"
    assert isinstance(event.timestamp, datetime)
    assert event.payload == {}
    assert event.metadata == {}


def test_base_event_auto_generates_ids():
    event = BaseEvent()
    assert event.event_id is not None
    assert event.correlation_id is not None
    assert event.trace_id is not None


def test_base_event_to_dict():
    event = BaseEvent(
        event_id="e1",
        event_type="TEST",
        aggregate_id="PRD-001",
        version=3,
    )
    d = event.to_dict()
    assert d["event_id"] == "e1"
    assert d["event_type"] == "TEST"
    assert d["aggregate_id"] == "PRD-001"
    assert d["version"] == 3
    assert isinstance(d["timestamp"], str)


def test_product_created_event():
    event = ProductCreatedEvent(
        aggregate_id="PRD-001",
        version=1,
        product_data={"name": "Widget", "price": 10.0},
    )
    assert event.event_type == "PRODUCT_CREATED"
    assert event.aggregate_id == "PRD-001"
    assert event.version == 1
    assert event.payload["name"] == "Widget"
    assert event.payload["price"] == 10.0


def test_product_updated_event():
    event = ProductUpdatedEvent(
        aggregate_id="PRD-001",
        version=2,
        previous_state={"name": "Old"},
        update_data={"name": "New"},
    )
    assert event.event_type == "PRODUCT_UPDATED"
    assert event.payload["before"]["name"] == "Old"
    assert event.payload["after"]["name"] == "New"


def test_product_deleted_event():
    event = ProductDeletedEvent(
        aggregate_id="PRD-001",
        version=3,
        previous_state={"name": "Widget", "price": 10.0},
    )
    assert event.event_type == "PRODUCT_DELETED"
    assert event.payload["before"]["name"] == "Widget"


def test_payload_immutability():
    data = {"name": "Widget", "tags": ["a", "b"]}
    event = ProductCreatedEvent(aggregate_id="PRD-001", version=1, product_data=data)
    data["name"] = "Hacked"
    data["tags"].append("c")
    assert event.payload["name"] == "Widget"
    assert event.payload["tags"] == ["a", "b"]


def test_event_idempotency_key():
    import uuid
    eid = str(uuid.uuid4())
    event = BaseEvent(event_id=eid)
    assert event.event_id == eid
