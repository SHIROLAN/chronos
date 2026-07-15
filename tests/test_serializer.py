from datetime import UTC

from app.events import BaseEvent
from app.kafka.serializer import EventSerializer


def test_serialize_deserialize_roundtrip():
    event = BaseEvent(
        event_id="e-001",
        event_type="TEST",
        aggregate_id="PRD-001",
        version=1,
        payload={"key": "value"},
    )
    data = EventSerializer.serialize(event)
    assert isinstance(data, bytes)

    deserialized = EventSerializer.deserialize(data)
    assert deserialized["event_id"] == "e-001"
    assert deserialized["event_type"] == "TEST"
    assert deserialized["aggregate_id"] == "PRD-001"
    assert deserialized["version"] == 1
    assert deserialized["payload"]["key"] == "value"


def test_serialize_handles_datetime():
    from datetime import datetime

    event = BaseEvent(
        event_id="e-002",
        event_type="TEST",
        timestamp=datetime(2024, 1, 1, tzinfo=UTC),
    )
    data = EventSerializer.serialize(event)
    deserialized = EventSerializer.deserialize(data)
    assert "2024-01-01" in deserialized["timestamp"]
