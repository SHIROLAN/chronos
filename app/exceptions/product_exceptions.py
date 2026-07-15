from typing import Any


class ChronosException(Exception):
    pass


class ProductNotFoundException(ChronosException):
    def __init__(self, product_id: str):
        self.product_id = product_id
        super().__init__(f"Product not found: {product_id}")


class DuplicateProductException(ChronosException):
    def __init__(self, product_id: str):
        self.product_id = product_id
        super().__init__(f"Duplicate product: {product_id}")


class ValidationException(ChronosException):
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        self.details = details or {}
        super().__init__(message)


class EventValidationError(ValidationException):
    def __init__(self, message: str, errors: list[str] | None = None):
        super().__init__(message, {"errors": errors or []})


class InvalidVersionException(ChronosException):
    def __init__(self, version: int, message: str | None = None):
        self.version = version
        super().__init__(
            message or f"Invalid version: {version}"
        )


class InvalidRollbackException(ChronosException):
    def __init__(self, aggregate_id: str, reason: str):
        self.aggregate_id = aggregate_id
        self.reason = reason
        super().__init__(
            f"Cannot rollback aggregate {aggregate_id}: {reason}"
        )


class RestoreFailedException(ChronosException):
    def __init__(self, aggregate_id: str, reason: str):
        self.aggregate_id = aggregate_id
        self.reason = reason
        super().__init__(
            f"Restore failed for aggregate {aggregate_id}: {reason}"
        )
