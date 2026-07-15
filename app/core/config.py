from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Chronos"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB: str = "chronos"

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    LOG_LEVEL: str = "INFO"

    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_GROUP_ID: str = "chronos-event-store"

    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_READ: str = "1000/minute"
    RATE_LIMIT_MUTATION: str = "100/minute"
    RATE_LIMIT_EXPENSIVE: str = "10/minute"

    OTEL_SERVICE_NAME: str = "chronos"
    OTEL_EXPORTER_OTLP_ENDPOINT: str = ""
    OTEL_ENABLE_CONSOLE_EXPORT: bool = False
    ENABLE_TRACING: bool = True
    ENABLE_PROMETHEUS: bool = True

    JWT_SECRET_KEY: str = "chronos-super-secret-key-change-in-production"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    OUTBOX_POLL_INTERVAL: float = 1.0
    OUTBOX_BATCH_SIZE: int = 50

    CIRCUIT_BREAKER_ENABLED: bool = True

    MONGO_BACKUP_PATH: str = "./backups"
    MONGO_BACKUP_RETENTION_DAYS: int = 30

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def mongo_database(self) -> str:
        return self.MONGO_DB

    @property
    def redis_url(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
