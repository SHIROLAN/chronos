import json
from typing import Any

from app.events.base import BaseEvent


class EventSerializer:
    @staticmethod
    def serialize(event: BaseEvent) -> bytes:
        return json.dumps(event.to_dict(), default=str).encode("utf-8")

    @staticmethod
    def deserialize(data: bytes) -> dict[str, Any]:
        return json.loads(data.decode("utf-8"))
