from typing import Any


class DiffService:
    def compute(
        self,
        state_a: dict[str, Any],
        state_b: dict[str, Any],
        changed_keys: list[str],
    ) -> dict[str, Any]:
        changes: dict[str, Any] = {}
        for key in changed_keys:
            changes[key] = {
                "before": state_a.get(key),
                "after": state_b.get(key),
            }
        return {
            "version_a": state_a.get("version"),
            "version_b": state_b.get("version"),
            "changed_fields": changed_keys,
            "changes": changes,
        }
