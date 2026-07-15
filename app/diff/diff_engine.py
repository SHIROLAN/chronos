import logging
from typing import Any

from app.diff.json_diff import compute_json_patch

logger = logging.getLogger("chronos.diff_engine")


def _compare_states(
    state_a: dict[str, Any], state_b: dict[str, Any]
) -> dict[str, Any]:
    changes: dict[str, Any] = {}
    all_keys = set(state_a.keys()) | set(state_b.keys())
    for key in sorted(all_keys):
        val_a = state_a.get(key)
        val_b = state_b.get(key)
        if val_a != val_b:
            changes[key] = {
                "before": val_a,
                "after": val_b,
            }
    return changes


class DiffEngine:
    def compare_states(
        self,
        state_a: dict[str, Any],
        state_b: dict[str, Any],
        version_a: int,
        version_b: int,
    ) -> dict[str, Any]:
        field_changes = _compare_states(state_a, state_b)
        return {
            "version_a": version_a,
            "version_b": version_b,
            "changed_fields": list(field_changes.keys()),
            "changes": field_changes,
        }

    def json_patch(
        self, state_a: dict[str, Any], state_b: dict[str, Any]
    ) -> list[dict[str, Any]]:
        return compute_json_patch(state_a, state_b)
