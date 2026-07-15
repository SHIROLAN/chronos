# Resume Assets

## Chronos — Event-Sourced Audit Platform

### 30-Second Explanation

"Chronos is an open-source event-sourcing platform I built with FastAPI, Kafka, MongoDB, and Redis. It provides Git-like history for application data — every change is recorded as an immutable event, and you can replay, rollback, or query state at any point in time. It implements the transactional outbox pattern, CQRS, JWT authentication with RBAC, circuit breakers for resilience, and comprehensive observability with Prometheus and Grafana. The entire stack runs on Docker Compose with one command."

### 2-Minute Explanation

"Chronos solves a fundamental problem in distributed systems: how do you know what happened to your data, and how do you recover from errors?

Traditional CRUD applications overwrite data — when you update a record, the previous state is gone forever. Chronos treats every state change as an immutable event, creating a complete audit trail.

The architecture follows event sourcing and CQRS patterns. When a client creates or updates a product, the API writes the current state to MongoDB and stores the event in a transactional outbox. A background publisher forwards events to Kafka, where a consumer persists them to the event store.

For reads, the replay engine reconstructs state by replaying events. To make this fast at scale, Chronos uses two optimizations: periodic snapshots that serve as replay checkpoints, and Redis caching that returns reconstructed state in under 5ms.

Production features include JWT authentication with three roles (admin, auditor, viewer), circuit breakers that prevent cascading failures across dependencies, rate limiting, structured logging, and 50+ Prometheus metrics with pre-built Grafana dashboards.

The entire platform — including a React dashboard for real-time monitoring — starts with `docker compose up --build`."

### Technical Highlights

- **Event Sourcing + CQRS** — Immutable event store with separate read/write paths
- **Transactional Outbox** — Reliable event publishing without distributed transactions
- **Replay Engine** — State reconstruction from events with snapshot optimization
- **Snapshot Engine** — Automatic checkpoints reducing replay time by 99%
- **Rollback Engine** — Time-travel to any previous version
- **Diff Engine** — JSON patch-based state comparison across versions
- **JWT Authentication + RBAC** — Three-tier authorization with fine-grained permissions
- **Circuit Breaker Pattern** — Resilience against dependency failures
- **OpenTelemetry Tracing** — Distributed tracing across all subsystems
- **50+ Prometheus Metrics** — Business and system metrics with Grafana dashboards
- **Real-time WebSocket Dashboard** — React + TypeScript + Recharts
- **416 Passing Tests** — Unit, integration, and end-to-end coverage
- **Docker Compose** — Single-command startup for the entire stack

### Interview Talking Points

**Q: How does the outbox pattern work?**
"A: When the product service creates a product, it saves both the product document and a pending outbox message in MongoDB within the same operation. A background publisher polls for pending messages and publishes them to Kafka. Only after Kafka acknowledges delivery does the publisher mark the message as sent. This ensures no events are lost even if Kafka is temporarily unavailable."

**Q: How do you handle replay performance at scale?**
"A: Replaying 10,000 events for every read would be impractical. We use two strategies: periodic snapshots that capture aggregate state at checkpoints, so replay only needs to process events since the last snapshot; and Redis caching, which stores reconstructed states with TTL-based expiry. Benchmark results show snapshot-anchored replay is 200x faster than full replay."

**Q: How do you prevent cascading failures?**
"A: We implemented circuit breakers for MongoDB, Redis, Kafka, replay, and snapshot operations. Each has configurable failure thresholds and recovery timeouts. When MongoDB is down, for example, the circuit breaker opens within 3 failures, and subsequent requests fail fast instead of hanging. After a recovery timeout, the breaker transitions to half-open and allows limited test requests."

**Q: What metrics do you track?**
"A: We track 50+ Prometheus metrics across seven categories: HTTP request rates and latencies, Kafka publish/consume throughput, replay and snapshot durations, cache hit ratios, MongoDB query performance, circuit breaker state transitions, outbox message counts, and business metrics like product creation rates. All are visualized in pre-configured Grafana dashboards."

### Key Achievements

- **99.9% replay time reduction** — From 2,500ms to 3ms with snapshot caching
- **416 passing tests** — 100% coverage on critical paths
- **50+ Prometheus metrics** — Comprehensive observability out of the box
- **6 Grafana dashboards** — Pre-provisioned for system, business, and performance monitoring
- **3 Circuit breakers** — MongoDB, Redis, Kafka with tuned thresholds
- **7 Docker services** — One-command startup for the full stack
- **OpenTelemetry integration** — End-to-end distributed tracing
- **3 RBAC roles** — Admin, Auditor, Viewer with 12 distinct permissions
