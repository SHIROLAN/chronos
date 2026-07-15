import logging
from typing import Any

from app.diff.diff_engine import DiffEngine
from app.exceptions import ProductNotFoundException
from app.replay.replay_engine import ReplayEngine

logger = logging.getLogger("chronos.compare_service")


class CompareService:
    def __init__(
        self, replay_engine: ReplayEngine, diff_engine: DiffEngine
    ) -> None:
        self._engine = replay_engine
        self._diff = diff_engine

    async def compare_versions(
        self, product_id: str, version_a: int, version_b: int
    ) -> dict[str, Any]:
        if version_a < 1 or version_b < 1:
            raise ValueError("Versions must be >= 1")
        if version_a == version_b:
            raise ValueError("Versions must be different")
        state_a, state_b, _ = await self._engine.compare_versions(
            product_id, version_a, version_b
        )
        return self._diff.compare_states(
            state_a, state_b, version_a, version_b
        )

    async def compare_timestamps(
        self,
        product_id: str,
        timestamp_a: str,
        timestamp_b: str,
    ) -> dict[str, Any]:
        agg_a, _ = await self._engine.replay_to_timestamp(
            product_id, timestamp_a
        )
        agg_b, _ = await self._engine.replay_to_timestamp(
            product_id, timestamp_b
        )
        state_a = agg_a.current_state()
        state_b = agg_b.current_state()
        version_a = agg_a.version
        version_b = agg_b.version
        return self._diff.compare_states(
            state_a, state_b, version_a, version_b
        )

    async def compare_current(
        self, product_id: str, version: int
    ) -> dict[str, Any]:
        current_agg, _ = await self._engine.current_state(product_id)
        current_state = current_agg.current_state()
        if not current_state.get("name") and not current_agg.deleted:
            raise ProductNotFoundException(product_id)
        target_agg, _ = await self._engine.replay_to_version(
            product_id, version
        )
        target_state = target_agg.current_state()
        return self._diff.compare_states(
            target_state,
            current_state,
            current_agg.version,
            current_agg.version,
        )

    async def json_patch_versions(
        self, product_id: str, version_a: int, version_b: int
    ) -> list[dict[str, Any]]:
        state_a, state_b, _ = await self._engine.compare_versions(
            product_id, version_a, version_b
        )
        return self._diff.json_patch(state_a, state_b)
