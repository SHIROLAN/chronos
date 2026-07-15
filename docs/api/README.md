# API Documentation

## Authentication

### POST /auth/login
Authenticate user and receive JWT tokens.

**Request:**
```json
{"username": "admin", "password": "admin123"}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {"user_id": "admin", "role": "admin"}
}
```

**Errors:**
| Status | Description |
|--------|-------------|
| 401 | Invalid credentials |

### POST /auth/refresh
Refresh an expired access token.

**Request:** `{"refresh_token": "..."}`

**Response (200):**
```json
{"access_token": "...", "token_type": "bearer"}
```

### GET /auth/me
Get current authenticated user info.

**Headers:** `Authorization: Bearer <token>`

**Response (200):**
```json
{"user_id": "admin", "role": "admin"}
```

## Products

### POST /api/v1/products
Create a new product (requires `products:write`).

**Request:**
```json
{
  "name": "Widget Pro",
  "description": "A premium widget",
  "price": 29.99,
  "stock": 100,
  "category": "electronics"
}
```

**Response (201):**
```json
{
  "product_id": "PRD-000042",
  "name": "Widget Pro",
  "description": "A premium widget",
  "price": 29.99,
  "stock": 100,
  "category": "electronics",
  "status": "active",
  "version": 1,
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "deleted_at": null
}
```

### GET /api/v1/products
List all products.

**Query Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| category | string | Filter by category |
| status | string | Filter by status |
| min_price | float | Minimum price |
| max_price | float | Maximum price |
| search | string | Text search |

### GET /api/v1/products/{product_id}
Get a single product.

### PATCH /api/v1/products/{product_id}
Update a product (requires `products:write`).

### DELETE /api/v1/products/{product_id}
Soft-delete a product (requires `products:delete`).

## Events (Event Store)

### GET /api/v1/events
Query the immutable event store.

**Query Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| page | int | Page number (default: 1) |
| limit | int | Items per page (default: 20, max: 100) |
| event_type | string | Filter by event type |
| aggregate_id | string | Filter by aggregate ID |
| date_from | string | Start date (ISO format) |
| date_to | string | End date (ISO format) |

### GET /api/v1/events/{event_id}
Get a specific event by ID.

### GET /api/v1/events/product/{aggregate_id}
Get all events for a product aggregate.

## Replay

### GET /api/v1/products/{product_id}/state
Get the current reconstructed state for a product.

### GET /api/v1/products/{product_id}/state/version/{version}
Get state at a specific version.

### GET /api/v1/products/{product_id}/state/time?timestamp=2024-01-01T00:00:00Z
Get state at a specific point in time.

### GET /api/v1/products/{product_id}/timeline
Get the full event timeline for a product.

### GET /api/v1/products/{product_id}/compare?version_a=1&version_b=5
Compare two versions of a product's state.

## Snapshots

### POST /api/v1/snapshots/{aggregate_id}
Create a snapshot for an aggregate.

### GET /api/v1/snapshots/{aggregate_id}
Get the latest snapshot.

### GET /api/v1/snapshots/{aggregate_id}/history
Get snapshot history.

### GET /api/v1/snapshots/stats
Get snapshot statistics.

## Rollback

### POST /api/v1/products/{product_id}/rollback/preview
Preview a rollback to a specific version.

### POST /api/v1/products/{product_id}/rollback
Execute a rollback to a specific version.

### POST /api/v1/products/{product_id}/rollback/time
Execute a rollback to a specific timestamp.

## Cache

### GET /api/v1/cache/stats
Get Redis cache statistics (hit rate, misses, etc.).

### GET /api/v1/cache/health
Check Redis connection health.

## System

### GET /system/status
Comprehensive system health status.

### GET /system/metrics
System performance metrics.

### GET /system/connections
Active WebSocket connection info.

### GET /system/benchmark
Performance benchmarks for replay and snapshot operations.

### GET /health
Simple health check endpoint.

### GET /metrics
Prometheus metrics endpoint (plaintext).

### GET /
Root welcome message.

## Outbox (Admin)

### GET /api/v1/outbox/stats
Get outbox message statistics.

### POST /api/v1/outbox/cleanup?days=7
Cleanup old outbox messages.

## Circuit Breakers (Admin)

### GET /api/v1/circuit-breakers
List all circuit breaker states.

### POST /api/v1/circuit-breakers/reset
Reset all circuit breakers.

## WebSocket

### WS /ws
Connect to the real-time event dashboard.

**Events:**
| Event | Description |
|-------|-------------|
| event_created | New event in the store |
| product_created | Product created |
| product_updated | Product updated |
| product_deleted | Product deleted |
| replay_completed | Replay operation finished |
| snapshot_created | Snapshot created |
| consumer_status | Kafka consumer status |
| system_status | System health status |

## API v2

All v1 endpoints are available under `/api/v2/` with identical semantics.
