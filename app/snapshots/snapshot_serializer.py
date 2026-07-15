import hashlib
import json
from datetime import datetime
from typing import Any
from uuid import UUID


class SnapshotSerializer:
    def serialize(self, state: dict[str, Any]) -> str:
        return json.dumps(
            state,
            sort_keys=True,
            default=self._json_default,
            separators=(",", ":"),
        )

    def hash_state(self, state: dict[str, Any]) -> str:
        serialized = self.serialize(state)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def to_json_safe(self, state: dict[str, Any]) -> dict[str, Any]:
        return json.loads(
            json.dumps(state, sort_keys=True, default=self._json_default)
        )

    @staticmethod
    def _json_default(obj: Any) -> Any:
        if isinstance(obj, UUID):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
