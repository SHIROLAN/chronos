from pydantic_settings import BaseSettings, SettingsConfigDict


class SnapshotConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_prefix="SNAPSHOT_",
    )

    INTERVAL: int = 5
    ENABLED: bool = True
    VALIDATE_INTEGRITY: bool = False

    @property
    def should_snapshot(self) -> bool:
        return self.INTERVAL > 0 and self.ENABLED


snapshot_config = SnapshotConfig()
