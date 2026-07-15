# Architecture Documentation

## Context Diagram

```mermaid
C4Context
  title System Context - Chronos

  Person(client, "Client Application", "Dashboard, Mobile App, CLI")
  Person(admin, "Administrator", "System Admin")

  System(chronos, "Chronos", "Event-sourced audit platform with Git-like history, replay, rollback, and time-travel queries")

  System_Ext(mongodb, "MongoDB", "Primary event store and document database")
  System_Ext(kafka, "Apache Kafka", "Event streaming and message broker")
  System_Ext(redis, "Redis", "Cache layer and session store")

  Rel(client, chronos, "REST/WS API", "HTTP/WebSocket")
  Rel(admin, chronos, "Monitor & Configure", "HTTP")
  Rel(chronos, mongodb, "Persist events & state", "Motor (async)")
  Rel(chronos, kafka, "Publish & consume events", "aiokafka")
  Rel(chronos, redis, "Cache replay results", "redis-py")
```

## Container Diagram

```mermaid
C4Container
  title Container Diagram - Chronos

  Person(client, "Client", "Web/Mobile App")

  System_Boundary(chronos_system, "Chronos") {
    Container(fastapi, "FastAPI Application", "Python 3.12", "REST API, WebSocket, Event handlers")
    Container(frontend, "React Dashboard", "TypeScript, Vite 5", "Web UI for monitoring and management")
    ContainerDb(mongodb, "MongoDB", "Document Store", "Events, Products, Snapshots, Outbox")
    ContainerDb(redis, "Redis", "Cache", "Replay cache, Snapshot cache")
    ContainerDb(kafka, "Kafka", "Event Stream", "Product events topic")
  }

  System_Ext(prometheus, "Prometheus", "Metrics collection")
  System_Ext(grafana, "Grafana", "Dashboards")
  System_Ext(jaeger, "Jaeger", "Distributed tracing")

  Rel(client, fastapi, "HTTP/WS", "JSON")
  Rel(client, frontend, "HTTP", "React SPA")
  Rel(frontend, fastapi, "API calls", "JSON")
  Rel(fastapi, mongodb, "CRUD", "Motor")
  Rel(fastapi, kafka, "Publish/Subscribe", "aiokafka")
  Rel(fastapi, redis, "Cache", "redis-py")
  Rel(fastapi, prometheus, "Metrics endpoint", "/metrics")
  Rel(fastapi, jaeger, "Tracing", "OTLP")
  Rel(prometheus, grafana, "Data source")
```

## Component Diagram

```mermaid
C4Component
  title Component Diagram - Chronos

  Container_Boundary(api, "FastAPI Application") {
    Component(api_gateway, "API Gateway", "FastAPI Router", "Route requests, auth, rate limiting")
    Component(auth, "Auth Module", "JWT + RBAC", "Login, token validation, role checks")
    Component(outbox, "Outbox Pattern", "Transactional Outbox", "Reliable event publishing via MongoDB")
    Component(producer, "Kafka Producer", "aiokafka", "Publish events to topics")
    Component(consumer, "Kafka Consumer", "aiokafka", "Consume and persist events")
    Component(replay, "Replay Engine", "Event Sourcing", "State reconstruction from events")
    Component(snapshot, "Snapshot Engine", "CQRS", "Aggregate state checkpoints")
    Component(rollback, "Rollback Engine", "Event Sourcing", "Version rollback via compensation")
    Component(diff, "Diff Engine", "JSON Patch", "State comparison between versions")
    Component(cache, "Cache Layer", "Redis Cache", "Replay and snapshot caching")
    Component(metrics, "Metrics", "Prometheus + OTEL", "Business and system metrics")
    Component(ws, "WebSocket", "FastAPI WS", "Real-time dashboard updates")
  }

  Rel(api_gateway, auth, "Auth check", "JWT")
  Rel(api_gateway, outbox, "Publish events", "Transactional outbox")
  Rel(outbox, producer, "Forward events", "aiokafka")
  Rel(consumer, replay, "Store events", "Event store")
  Rel(replay, cache, "Cache states", "Redis")
  Rel(replay, snapshot, "Load snapshot", "MongoDB")
  Rel(rollback, replay, "Rebuild state", "Events")
  Rel(diff, replay, "Compare versions", "States")
  Rel(metrics, api_gateway, "Instrument", "Middleware")
```

## Sequence Diagrams

### Product Update Flow

```mermaid
sequenceDiagram
  participant Client
  participant API as FastAPI
  participant Auth as Auth Module
  participant Outbox as Outbox (MongoDB)
  participant Kafka
  participant Consumer as Kafka Consumer
  participant Store as Event Store (MongoDB)
  participant Snapshot as Snapshot Engine
  participant Redis

  Client->>API: PATCH /products/{id}
  API->>Auth: Verify JWT + RBAC
  Auth-->>API: Authorized
  API->>API: Update product in MongoDB
  API->>Outbox: Store ProductUpdated event
  Outbox-->>API: {message_id}
  API-->>Client: 200 OK
  Outbox->>Kafka: Publish event (background)
  Kafka->>Consumer: Deliver event
  Consumer->>Store: Persist event
  Store-->>Consumer: {event_id}
  Consumer->>Snapshot: Check snapshot threshold
  Snapshot->>Redis: Cache current state
  Consumer-->>Kafka: Commit offset
```

### Replay Flow

```mermaid
sequenceDiagram
  participant Client
  participant API as FastAPI
  participant Replay as Replay Engine
  participant Redis
  participant Snapshot as Snapshot Store
  participant Events as Event Store

  Client->>API: GET /products/{id}/state?version=5
  API->>Replay: get_state(product_id, version)
  Replay->>Redis: Check cache
  alt Cache hit
    Redis-->>Replay: Cached state
  else Cache miss
    Replay->>Snapshot: Find nearest snapshot <= version
    alt Snapshot found
      Snapshot-->>Replay: Base state at version 3
      Note over Replay,Events: Replay events 4..5
    else No snapshot
      Note over Replay,Events: Replay all events 1..5
    end
    Events-->>Replay: Event list
    Replay->>Replay: Apply events to build state
    Replay->>Redis: Cache result
  end
  Replay-->>API: Reconstructed state
  API-->>Client: {state, statistics}
```

### Rollback Flow

```mermaid
sequenceDiagram
  participant Client
  participant API as FastAPI
  participant Rollback as Rollback Engine
  participant Replay as Replay Engine
  participant Events as Event Store
  participant Kafka
  participant Products as Product Store

  Client->>API: POST /products/{id}/rollback
  API->>Rollback: execute_rollback(product_id, target_version)
  Rollback->>Replay: get_state(product_id, target_version)
  Replay->>Events: Load events up to target_version
  Events-->>Replay: Event list
  Replay-->>Rollback: Target state
  Rollback->>Products: Save restored state
  Products-->>Rollback: {version: target_version}
  Rollback->>Kafka: Publish ProductRolledBack event
  Kafka-->>Rollback: Ack
  Rollback-->>API: Rollback result
  API-->>Client: {state, statistics}
```

### Outbox Pattern Flow

```mermaid
sequenceDiagram
  participant Service as Product Service
  participant OutboxRepo as Outbox Repository
  participant MongoDB
  participant Publisher as Outbox Publisher
  participant Kafka

  Service->>OutboxRepo: save(OutboxMessage{PENDING})
  OutboxRepo->>MongoDB: insert_one(message)
  MongoDB-->>OutboxRepo: {ack}
  OutboxRepo-->>Service: message_id
  Note over Publisher: Background loop (every 1s)
  loop Every poll_interval
    Publisher->>OutboxRepo: get_pending(batch_size)
    OutboxRepo->>MongoDB: find({status:PENDING}).limit(50)
    MongoDB-->>OutboxRepo: [messages]
    Publisher->>Kafka: send_and_wait(topic, payload)
    alt Success
      Publisher->>OutboxRepo: mark_sent(message_id)
      OutboxRepo->>MongoDB: update({status:SENT})
    else Failure
      Publisher->>OutboxRepo: mark_failed(message_id, error)
      OutboxRepo->>MongoDB: update({status:FAILED})
    end
  end
```

### Cache Flow

```mermaid
sequenceDiagram
  participant Client
  participant API as FastAPI
  participant Cache as Redis Cache
  participant Snapshot as Snapshot Store
  participant Events as Event Store

  Client->>API: GET /products/{id}/state
  API->>Cache: get_cached_state(product_id, version)
  alt Cache Hit
    Cache-->>API: Cached state
    API-->>Client: Response (fast)
  else Cache Miss
    Cache-->>API: null
    API->>Snapshot: get_snapshot(product_id)
    alt Snapshot Found
      Snapshot-->>API: Base state + version
      API->>Events: get_events_after(version)
    else No Snapshot
      API->>Events: get_all_events(product_id)
    end
    Events-->>API: Events array
    API->>API: Apply events sequentially
    API->>Cache: cache_state(product_id, version, state)
    API-->>Client: Response
  end
```
