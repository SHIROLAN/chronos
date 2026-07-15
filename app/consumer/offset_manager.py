import logging

logger = logging.getLogger("chronos.offset_manager")


class OffsetManager:
    def __init__(self) -> None:
        self._offsets: dict[str, int] = {}

    def record(self, topic: str, partition: int, offset: int) -> None:
        key = f"{topic}:{partition}"
        self._offsets[key] = max(self._offsets.get(key, 0), offset)

    def get_last_committed(self, topic: str, partition: int) -> int | None:
        return self._offsets.get(f"{topic}:{partition}")

    def reset(self) -> None:
        self._offsets.clear()

    @property
    def offsets(self) -> dict[str, int]:
        return dict(self._offsets)
