import logging
from typing import Any

from app.exceptions import ProductNotFoundException
from app.replay.diff_service import DiffService
from app.replay.replay_engine import ReplayEngine
from app.replay.replay_statistics import ReplayStatistics

logger = logging.getLogger("chronos.replay_service")


class ReplayService:
    def __init__(
        self, replay_engine: ReplayEngine, diff_service: DiffService
    ) -> None:
        self._engine = replay_engine
        self._diff = diff_service

    async def get_current_state(
        self, product_id: str
    ) -> tuple[dict[str, Any], ReplayStatistics]:
        aggregate, stats = await self._engine.current_state(
            product_id
        )
        state = aggregate.current_state()
        if not state.get("name") and not aggregate.deleted:
            raise ProductNotFoundException(product_id)
        return state, stats

    async def get_state_at_version(
        self, product_id: str, version: int
    ) -> tuple[dict[str, Any], ReplayStatistics]:
        aggregate, stats = await self._engine.replay_to_version(
            product_id, version
        )
        state = aggregate.current_state()
        if not state.get("name") and not aggregate.deleted:
            raise ProductNotFoundException(product_id)
        return state, stats

    async def get_state_at_timestamp(
        self, product_id: str, timestamp: str
    ) -> tuple[dict[str, Any], ReplayStatistics]:
        aggregate, stats = await self._engine.replay_to_timestamp(
            product_id, timestamp
        )
        state = aggregate.current_state()
        if not state.get("name") and not aggregate.deleted:
            raise ProductNotFoundException(product_id)
        return state, stats

    async def get_timeline(
        self, product_id: str
    ) -> list[dict[str, Any]]:
        events = await self._engine._repository.all_events(
            product_id
        )
        if not events:
            raise ProductNotFoundException(product_id)
        return events

    async def compare_versions(
        self, product_id: str, version_a: int, version_b: int
    ) -> dict[str, Any]:
        state_a, state_b, diffs = (
            await self._engine.compare_versions(
                product_id, version_a, version_b
            )
        )
        return self._diff.compute(state_a, state_b, diffs)
