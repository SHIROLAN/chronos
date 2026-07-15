# Changelog

All notable changes to Chronos will be documented in this file.

## [0.2.0] - 2024-07-15

### Added
- Transactional Outbox Pattern with MongoDB-backed message store
- Background outbox publisher with configurable poll interval and batch size
- JWT Authentication with access and refresh tokens
- RBAC with Admin, Auditor, and Viewer roles
- Role-based permission system
- Login, refresh, and user info endpoints
- Circuit Breaker with CLOSED/OPEN/HALF_OPEN states
- Circuit breaker registry for managing multiple breakers
- Graceful shutdown with outbox flush on SIGTERM/SIGINT
- Security headers middleware (CSP, X-Frame-Options, HSTS, etc.)
- SecureHeaders, Correlation, and Prometheus middleware stack
- Service degradation and rapid request burst resilience tests
- Integration tests for auth, API versioning, and security headers
- Load testing script (httpx-based, concurrent read/write)
- Chaos testing script (6 resilience scenarios)
- MongoDB backup and restore utilities
- API v2 router for forward-compatible versioning
- Environment configuration profiles (dev, staging, prod)
- Outbox, circuit breaker, and auth Prometheus metrics
- Outbox and circuit breaker admin endpoints
- pydantic-settings configuration for all new features
- PyJWT and pybreaker dependencies

### Changed
- ProductService now persists events to outbox instead of direct Kafka publish
- ProductService falls back to direct Kafka publish if outbox is unavailable
- Lifespan handler extended with outbox publisher lifecycle
- Observability lifespan merged into main lifespan
- Dependencies module reorganized with outbox service singleton
- MongoDB indexes extended for outbox_messages collection

## [0.1.0] - 2024-06-01

### Added
- FastAPI application with clean architecture
- MongoDB (Motor) async database layer
- Redis (redis-py) async cache layer
- Kafka (aiokafka) event producer/consumer
- Event sourcing with immutable event store
- CQRS pattern with separate read/write paths
- Replay engine with version and timestamp queries
- Snapshot engine for replay optimization
- Rollback engine with preview and execute
- Diff engine for state comparison
- Redis cache layer with replay and snapshot caching
- WebSocket dashboard with event timeline
- Prometheus metrics (HTTP, Kafka, Replay, Snapshot, Cache, MongoDB, Business)
- OpenTelemetry tracing with OTLP export
- Structured JSON logging
- Rate limiting via slowapi
- Dead letter queue for failed events
- Retry policy with exponential backoff and jitter
- Docker Compose for development environment
- CI/CD with GitHub Actions
- Frontend dashboard (React + TypeScript + Vite)
- 400+ unit, integration, and end-to-end tests
