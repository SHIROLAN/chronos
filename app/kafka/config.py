from dataclasses import dataclass


@dataclass
class KafkaConfig:
    bootstrap_servers: str = "localhost:9092"
    client_id: str = "chronos-producer"
    group_id: str = "chronos-event-store"
    compression_type: str = "gzip"
    linger_ms: int = 5
    enable_idempotence: bool = True
    acks: str = "all"
    max_request_size: int = 1048576
    session_timeout_ms: int = 30000
    heartbeat_interval_ms: int = 10000
    auto_offset_reset: str = "earliest"
    enable_auto_commit: bool = False
    max_poll_records: int = 500
    poll_timeout_ms: int = 1000

    security_protocol: str = "PLAINTEXT"
    sasl_mechanism: str | None = None
    sasl_plain_username: str | None = None
    sasl_plain_password: str | None = None
    ssl_cafile: str | None = None
    ssl_certfile: str | None = None
    ssl_keyfile: str | None = None

    def to_producer_kwargs(self) -> dict:
        kwargs: dict = {
            "bootstrap_servers": self.bootstrap_servers,
            "client_id": self.client_id,
            "compression_type": self.compression_type,
            "linger_ms": self.linger_ms,
            "enable_idempotence": self.enable_idempotence,
            "acks": self.acks,
            "max_request_size": self.max_request_size,
        }
        self._add_security_kwargs(kwargs)
        return kwargs

    def to_consumer_kwargs(self) -> dict:
        kwargs: dict = {
            "bootstrap_servers": self.bootstrap_servers,
            "group_id": self.group_id,
            "auto_offset_reset": self.auto_offset_reset,
            "enable_auto_commit": self.enable_auto_commit,
            "max_poll_records": self.max_poll_records,
            "session_timeout_ms": self.session_timeout_ms,
            "heartbeat_interval_ms": self.heartbeat_interval_ms,
        }
        self._add_security_kwargs(kwargs)
        return kwargs

    def _add_security_kwargs(self, kwargs: dict) -> None:
        if self.security_protocol != "PLAINTEXT":
            kwargs["security_protocol"] = self.security_protocol
        if self.sasl_mechanism:
            kwargs["sasl_mechanism"] = self.sasl_mechanism
            kwargs["sasl_plain_username"] = self.sasl_plain_username
            kwargs["sasl_plain_password"] = self.sasl_plain_password
        if self.ssl_cafile:
            kwargs["ssl_cafile"] = self.ssl_cafile
        if self.ssl_certfile:
            kwargs["ssl_certfile"] = self.ssl_certfile
        if self.ssl_keyfile:
            kwargs["ssl_keyfile"] = self.ssl_keyfile
