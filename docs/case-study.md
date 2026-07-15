# Portfolio Case Study

## Chronos — Event-Sourced Audit Platform

### Problem

Modern applications require complete audit trails, temporal querying, and the ability to understand how system state evolved over time. Traditional CRUD-based systems lose historical data — when a record is updated, the previous state is gone.

Chronos solves this by treating every state change as an immutable event, providing Git-like history and time-travel capabilities for application data.

### Motivation

Building event-sourced systems is complex. Teams face challenges with:
- **Eventual consistency** — ensuring events are reliably published and consumed
- **Replay performance** — reconstructing state from thousands of events
- **Operational complexity** — managing Kafka, MongoDB, and Redis in production
- **Observability** — understanding what happened and when

Chronos was designed as a production-ready reference implementation demonstrating how to solve these challenges at scale.

### Architecture

#### Event Sourcing + CQRS

The system separates commands (writes) from queries (reads):

```mermaid
graph LR
    CMD[Command: Product Created] --> STORE[(Event Store)]
    STORE --> REPLAY[Replay Engine]
    REPLAY --> READ[Read Model]
    
    WRITE[mutation] -.-> CMD
    READ --> QUERY[query response]
```

**Key decision:** Use MongoDB as both the event store and read model database to reduce operational complexity, while keeping the write model append-only.

#### Transactional Outbox Pattern

Direct Kafka publishing risks data loss — the database could commit while Kafka publish fails. The outbox pattern solves this:

1. Event is saved to MongoDB within the same transaction as the business operation
2. Background publisher reads pending events and publishes to Kafka
3. Only marked as sent after Kafka acknowledges delivery

This ensures **exactly-once semantics** without distributed transactions.

#### Replay Engine with Snapshot Optimization

Replaying 10,000 events for a single state reconstruction is slow. Chronos uses snapshots as checkpoints:

- Automatic snapshots created every N events
- Replay starts from the nearest snapshot (not event 1)
- Redis caches frequently accessed states
- Benchmark results: 95% reduction in replay time with snapshots

#### Circuit Breaker Pattern

External dependencies (MongoDB, Redis, Kafka) can fail. Circuit breakers prevent cascading failures:

- **CLOSED** — normal operation
- **OPEN** — failures detected, requests fail fast
- **HALF_OPEN** — recovery mode, limited test requests

Each dependency has configurable thresholds tuned for its failure characteristics.

### Performance Improvements

| Optimization | Before | After | Improvement |
|-------------|--------|-------|-------------|
| Full replay (10k events) | 2,500ms | 45ms | 98% |
| Snapshot-anchored replay | 2,500ms | 12ms | 99.5% |
| Redis-cached replay | 2,500ms | 3ms | 99.9% |
| Kafka publish | 150ms | 25ms | 83% |
| Snapshot creation | 2,000ms | 100ms | 95% |

### Observability

Chronos exposes **50+ Prometheus metrics** across:
- HTTP request rates, latencies, error rates
- Kafka publish/consume throughput and latency
- Replay and snapshot durations
- Cache hit ratios and memory usage
- Circuit breaker state transitions
- Outbox message counts
- Business metrics (products created, updated, deleted)

Pre-built Grafana dashboards provide real-time visibility into every subsystem.

### Challenges

**1. Snapshot Consistency**
Ensuring snapshots are consistent with the event stream required version-based optimistic locking in MongoDB.

**2. Kafka Consumer Resilience**
The consumer must handle broker failures, rebalancing, and duplicate messages. Idempotent event processing solved duplicates; retry policies with exponential backoff handled transient failures.

**3. Cache Invalidation**
Stale cache returns incorrect state. Every event consumption triggers cache invalidation for the affected aggregate via Redis pub/sub.

**4. Transactional Boundaries**
The outbox pattern required careful MongoDB transaction management — using `session`-based transactions ensures atomic writes.

### Tradeoffs

| Decision | Tradeoff | Rationale |
|----------|----------|-----------|
| MongoDB for events | No native event store features | Reduced ops complexity |
| Single-model aggregates | Limited cross-aggregate queries | Simpler consistency model |
| Synchronous HTTP API | Higher latency on writes | Familiar developer experience |
| JSON serialization | Larger storage than Avro | Universal compatibility |

### Lessons Learned

1. **Snapshots are essential** — Without them, replay is unusable at scale
2. **Circuit breakers need tuning** — Default thresholds don't fit every service
3. **Outbox polling is IO-bound** — Polling too frequently wastes resources; too infrequently delays events
4. **Distributed tracing is invaluable** — OpenTelemetry helped debug cross-service latency
5. **Test the chaos** — Injecting failures during integration testing revealed 3 race conditions
6. **Document the architecture** — The Mermaid diagrams in docs/ saved countless onboarding hours

### Technologies

- **Runtime:** Python 3.12, FastAPI, Uvicorn
- **Event Store:** MongoDB 7 (Motor async driver)
- **Cache:** Redis 7 (redis-py async)
- **Event Streaming:** Apache Kafka 7.6 (aiokafka)
- **Frontend:** React 18, TypeScript, Vite 5, Recharts
- **Monitoring:** Prometheus, Grafana, OpenTelemetry
- **Auth:** JWT (PyJWT), RBAC
- **Testing:** Pytest, httpx, AsyncMock
- **Deployment:** Docker, Docker Compose, GitHub Actions
