from typing import Any

from pydantic import BaseModel


class PreviewRollbackRequest(BaseModel):
    target_version: int


class ExecuteRollbackRequest(BaseModel):
    aggregate_id: str
    target_version: int
    reason: str = "Manual rollback"


class RollbackTimestampRequest(BaseModel):
    aggregate_id: str
    timestamp: str
    reason: str = "Manual rollback"


class ChangeDetail(BaseModel):
    before: Any = None
    after: Any = None


class PreviewRollbackResponse(BaseModel):
    aggregate_id: str
    target_version: int
    current_version: int
    changes: dict[str, ChangeDetail]
    can_restore: bool
    warnings: list[str]


class ExecuteRollbackResponse(BaseModel):
    aggregate_id: str
    restored_from_version: int
    new_version: int
    restored_state: dict[str, Any]
    event_published: bool
