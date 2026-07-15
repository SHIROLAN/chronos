from abc import ABC, abstractmethod
from typing import Any


class AggregateRoot(ABC):
    def __init__(self, aggregate_id: str = "") -> None:
        self._aggregate_id = aggregate_id
        self._version: int = 0
        self._state: dict[str, Any] = {}
        self._deleted: bool = False

    @property
    def aggregate_id(self) -> str:
        return self._aggregate_id

    @property
    def version(self) -> int:
        return self._version

    @property
    def deleted(self) -> bool:
        return self._deleted

    def apply(self, event: dict[str, Any]) -> None:
        self._version = event.get("version", self._version + 1)
        self._apply_event(event)

    def replay(self, events: list[dict[str, Any]]) -> None:
        self.reset()
        for event in sorted(events, key=lambda e: e.get("version", 0)):
            self.apply(event)

    def current_state(self) -> dict[str, Any]:
        return {**self._state, "deleted": self._deleted, "version": self._version}

    def reset(self) -> None:
        self._version = 0
        self._state = {}
        self._deleted = False

    @abstractmethod
    def _apply_event(self, event: dict[str, Any]) -> None:
        pass

    @abstractmethod
    def supported_event_types(self) -> list[str]:
        pass
