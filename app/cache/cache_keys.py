class CacheKeys:
    SNAPSHOT_PREFIX = "snapshot"
    VERSION_PREFIX = "version"
    AGGREGATE_PREFIX = "aggregate"
    REPLAY_PREFIX = "replay"

    REPLAY_TTL_SECONDS = 1800

    @staticmethod
    def snapshot_index(aggregate_id: str) -> str:
        return f"snapshot:{aggregate_id}"

    @staticmethod
    def latest_version(aggregate_id: str) -> str:
        return f"version:{aggregate_id}"

    @staticmethod
    def aggregate_metadata(aggregate_id: str) -> str:
        return f"aggregate:{aggregate_id}"

    @staticmethod
    def replay_state(
        aggregate_id: str, version: int
    ) -> str:
        return f"replay:{aggregate_id}:version:{version}"

    @staticmethod
    def replay_current(aggregate_id: str) -> str:
        return f"replay:{aggregate_id}:current"
