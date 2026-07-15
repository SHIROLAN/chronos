from pydantic import BaseModel, Field


class SnapshotResponse(BaseModel):
    snapshot_id: str = ""
    aggregate_id: str = ""
    aggregate_type: str = "Product"
    version: int = 0
    created_at: str = ""
    event_count: int = 0
    state_hash: str = ""
    snapshot_size: int = 0


class SnapshotHistoryResponse(BaseModel):
    snapshot_id: str = ""
    version: int = 0
    created_at: str = ""
    event_count: int = 0
    state_hash: str = ""
    snapshot_size: int = 0


class SnapshotStatsResponse(BaseModel):
    total_snapshots: int = 0
    average_snapshot_size: str = "0 KB"
    largest_snapshot: str = "0 KB"
    average_replay_events: int = 0


class CreateSnapshotResponse(BaseModel):
    status: str
    snapshot_id: str = ""
    aggregate_id: str = ""
    version: int = 0
    state_hash: str = ""
    snapshot_size: int = 0


class SnapshotStateResponse(BaseModel):
    snapshot_id: str = ""
    aggregate_id: str = ""
    version: int = 0
    state: dict = Field(default_factory=dict)
    state_hash: str = ""
