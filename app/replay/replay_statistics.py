from pydantic import BaseModel


class ReplayStatistics(BaseModel):
    version: int = 0
    events_processed: int = 0
    replay_time_ms: float = 0.0
    reconstructed: bool = False
    snapshot_used: bool = False
    snapshot_version: int = 0
    speed_improvement: str = ""
    cache_hit: bool = False
    cache_time_ms: float = 0.0
