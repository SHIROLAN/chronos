from pydantic import BaseModel, Field


class ReplayStateResponse(BaseModel):
    product_id: str
    name: str = ""
    description: str = ""
    price: float = 0.0
    stock: int = 0
    category: str = ""
    status: str = "active"
    deleted: bool = False
    version: int = 0


class ReplayStatisticsResponse(BaseModel):
    version: int = 0
    events_processed: int = 0
    replay_time_ms: float = 0.0
    reconstructed: bool = False
    snapshot_used: bool = False
    snapshot_version: int = 0
    speed_improvement: str = ""
    cache_hit: bool = False
    cache_time_ms: float = 0.0


class ReplayResultResponse(BaseModel):
    state: ReplayStateResponse
    statistics: ReplayStatisticsResponse


class TimelineEventResponse(BaseModel):
    event_id: str
    event_type: str
    aggregate_id: str
    aggregate_type: str
    version: int
    timestamp: str
    payload: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)
    correlation_id: str = ""
    trace_id: str = ""


class CompareResponse(BaseModel):
    version_a: int
    version_b: int
    changed_fields: list[str]
    changes: dict = Field(default_factory=dict)
