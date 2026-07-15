from typing import Any


def compute_json_patch(
    source: dict[str, Any], target: dict[str, Any]
) -> list[dict[str, Any]]:
    patches: list[dict[str, Any]] = []
    _generate_patches(source, target, "", patches)
    return patches


def _generate_patches(
    source: Any, target: Any, path: str, patches: list[dict[str, Any]]
) -> None:
    if source == target:
        return

    if isinstance(source, dict) and isinstance(target, dict):
        all_keys = set(source.keys()) | set(target.keys())
        for key in sorted(all_keys):
            current_path = f"{path}/{key}" if path else f"/{key}"
            if key not in source:
                patches.append({
                    "op": "add",
                    "path": current_path,
                    "value": target[key],
                })
            elif key not in target:
                patches.append({
                    "op": "remove",
                    "path": current_path,
                })
            else:
                _generate_patches(
                    source[key], target[key], current_path, patches
                )
    elif isinstance(source, list) and isinstance(target, list):
        if source != target:
            patches.append({
                "op": "replace",
                "path": path or "/",
                "value": target,
            })
    else:
        patches.append({
            "op": "replace",
            "path": path or "/",
            "value": target,
        })
