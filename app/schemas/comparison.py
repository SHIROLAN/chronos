from typing import Any

from pydantic import BaseModel


class ChangeDetail(BaseModel):
    before: Any = None
    after: Any = None


class ComparisonResponse(BaseModel):
    version_a: int
    version_b: int
    changed_fields: list[str]
    changes: dict[str, ChangeDetail]


class JsonPatchResponse(BaseModel):
    patches: list[dict[str, Any]]
