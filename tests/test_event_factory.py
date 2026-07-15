from app.utils.event_factory import EventFactory


def test_create_product_created():
    event = EventFactory.create_product_created(
        aggregate_id="PRD-001",
        version=1,
        product_data={"name": "Widget", "price": 10.0},
        correlation_id="corr-1",
        user_id="user-1",
    )
    assert event.event_type == "PRODUCT_CREATED"
    assert event.aggregate_id == "PRD-001"
    assert event.version == 1
    assert event.correlation_id == "corr-1"
    assert event.user_id == "user-1"
    assert event.payload["name"] == "Widget"


def test_create_product_updated():
    event = EventFactory.create_product_updated(
        aggregate_id="PRD-001",
        version=2,
        previous_state={"name": "Old"},
        update_data={"name": "New"},
    )
    assert event.event_type == "PRODUCT_UPDATED"
    assert event.payload["before"]["name"] == "Old"
    assert event.payload["after"]["name"] == "New"


def test_create_product_deleted():
    event = EventFactory.create_product_deleted(
        aggregate_id="PRD-001",
        version=3,
        previous_state={"name": "Widget"},
    )
    assert event.event_type == "PRODUCT_DELETED"
    assert event.payload["before"]["name"] == "Widget"


def test_factory_respects_optional_params():
    event = EventFactory.create_product_created(
        aggregate_id="PRD-002", version=1, product_data={"name": "Test"}
    )
    assert event.correlation_id is not None
    assert event.user_id == "system"
