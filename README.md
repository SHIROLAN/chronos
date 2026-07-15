<div align="center">
  <h1>⏳ Chronos</h1>
  <p><strong>Event-Sourced Audit Platform — Git-like History for Your Data</strong></p>

  <p>
    <a href="https://www.python.org/downloads/release/python-3120/">
      <img src="https://img.shields.io/badge/python-3.12-blue.svg" alt="Python 3.12">
    </a>
    <a href="https://fastapi.tiangolo.com">
      <img src="https://img.shields.io/badge/FastAPI-0.115-009688.svg" alt="FastAPI">
    </a>
    <a href="https://kafka.apache.org">
      <img src="https://img.shields.io/badge/Apache%20Kafka-7.6-231F20.svg" alt="Apache Kafka">
    </a>
    <a href="https://www.mongodb.com">
      <img src="https://img.shields.io/badge/MongoDB-7-47A248.svg" alt="MongoDB">
    </a>
    <a href="https://redis.io">
      <img src="https://img.shields.io/badge/Redis-7-DC382D.svg" alt="Redis">
    </a>
    <a href="https://www.docker.com">
      <img src="https://img.shields.io/badge/Docker-2496ED.svg?logo=docker&logoColor=white" alt="Docker">
    </a>
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License">
    </a>
    <a href="https://github.com/features/actions">
      <img src="https://img.shields.io/badge/CI-CD-2088FF.svg" alt="CI/CD">
    </a>
  </p>

  <h4>
    <a href="#quick-start">Quick Start</a> •
    <a href="#architecture">Architecture</a> •
    <a href="#features">Features</a> •
    <a href="#api-documentation">API Docs</a> •
    <a href="#benchmarks">Benchmarks</a> •
    <a href="#roadmap">Roadmap</a>
  </h4>
</div>

---

**Chronos** is a production-grade, open-source event-sourcing platform that provides **Git-like history, replay, rollback, snapshots, and time-travel queries** for your application data. Built with FastAPI, Kafka, MongoDB, Redis, and CQRS patterns, it's designed for developers who need complete audit trails and temporal data capabilities.

> One command to start: `docker compose up --build`

---

## Quick Start

```bash
# Clone and start everything
git clone https://github.com/yourusername/chronos.git
cd chronos
docker compose up --build

# Seed demo data (in another terminal)
uv run python scripts/seed_data.py
```

### Access the Platform

| Service | URL | Credentials |
|---------|-----|-------------|
| **API** | http://localhost:8000 | — |
| **Swagger UI** | http://localhost:8000/docs | — |
| **ReDoc** | http://localhost:8000/redoc | — |
| **Dashboard** | http://localhost:3000 | — |
| **Grafana** | http://localhost:3001 | admin / admin |
| **Prometheus** | http://localhost:9090 | — |
| **Kafka UI** | http://localhost:8080 | — |

### Default Users

| Username | Password | Role | Permissions |
|----------|----------|------|-------------|
| `admin` | `admin123` | Admin | Full access |
| `auditor` | `auditor123` | Auditor | Read + rollback preview |
| `viewer` | `viewer123` | Viewer | Read-only |

### Quick API Test

```bash
# Login
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# Create a product
curl -s -X POST http://localhost:8000/api/v1/products \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Widget Pro","price":29.99,"stock":100,"category":"electronics"}' | python -m json.tool

# Get event timeline
curl -s "http://localhost:8000/api/v1/events/product/PRD-000001" \
  -H "Authorization: Bearer $TOKEN" | python -m json.tool
```

---

## Architecture

```mermaid
graph TB
    subgraph "Presentation"
        FE[React Dashboard]
        SW[Swagger UI]
    end
    subgraph "API Layer"
        GW[FastAPI Gateway]
        MID[Middleware: Auth, CORS, Metrics]
        SV[Services: Product, Replay, Snapshot, Rollback]
    end
    subgraph "Infrastructure"
        OP[Outbox Pattern]
        CB[Circuit Breaker]
        RL[Rate Limiter]
    end
    subgraph "Streaming"
        KF[Apache Kafka]
    end
    subgraph "Storage"
        MG[(MongoDB)]
        RD[(Redis)]
    end
    subgraph "Observability"
        PM[Prometheus]
        GF[Grafana]
        JG[Jaeger]
    end

    FE --> GW
    SW --> GW
    GW --> MID
    MID --> SV
    
    SV --> OP
    OP --> KF
    KF --> MG
    SV --> MG
    SV --> RD
    
    GW --> CB
    GW --> RL
    
    MG --> PM
    RD --> PM
    GW --> PM
    PM --> GF
    GW --> JG
```

### How It Works

1. **Write path**: Client → API → Outbox → Kafka → Consumer → Event Store
2. **Read path**: Client → API → Replay Engine → (Cache | Snapshots + Events) → Response
3. **Rollback path**: Client → Rollback Service → Replay → Restore Event → Kafka → Consumer

---

## Features

### Core Features

| Feature | Description |
|---------|-------------|
| **Event Sourcing** | Immutable event store recording every state change |
| **CQRS** | Separate command (write) and query (read) paths |
| **Replay Engine** | Reconstruct state at any version or timestamp |
| **Snapshot Engine** | Automatic checkpoints for 200x faster replay |
| **Rollback Engine** | Time-travel to any previous state with preview |
| **Diff Engine** | JSON patch comparison between versions |
| **Event Timeline** | Full history for any aggregate |

### Infrastructure

| Component | Technology | Purpose |
|-----------|------------|---------|
| **API** | FastAPI (Python 3.12) | Async REST with OpenAPI docs |
| **Event Store** | MongoDB 7 | Immutable event persistence |
| **Cache** | Redis 7 | Replay caching, pub/sub |
| **Streaming** | Apache Kafka 7.6 | Reliable event distribution |
| **Container** | Docker Compose | One-command startup |

### Production Features

| Feature | Status |
|---------|--------|
| **JWT Authentication** | Access + refresh tokens |
| **RBAC** | Admin, Auditor, Viewer roles |
| **Transactional Outbox** | Reliable event publishing without data loss |
| **Circuit Breaker** | Resilience against dependency failures |
| **Rate Limiting** | Per-endpoint rate configuration |
| **Prometheus Metrics** | 50+ metrics across all subsystems |
| **Grafana Dashboards** | 6 pre-provisioned dashboards |
| **OpenTelemetry** | Distributed tracing with OTLP export |
| **Structured Logging** | JSON-formatted logs with context |
| **WebSocket Dashboard** | Real-time React + TypeScript frontend |
| **CI/CD** | GitHub Actions pipeline |
| **Health Checks** | MongoDB, Redis, Kafka, Consumer, Producer |
| **Security Headers** | CSP, HSTS, X-Frame-Options, XSS-Protection |

---

## Environment Variables

See [`.env.example`](.env.example) for the complete list.

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | `Chronos` | Application name |
| `ENVIRONMENT` | `development` | Runtime environment |
| `MONGO_URI` | `mongodb://mongodb:27017` | MongoDB connection string |
| `MONGO_DB` | `chronos` | MongoDB database name |
| `REDIS_HOST` | `redis` | Redis host |
| `REDIS_PORT` | `6379` | Redis port |
| `KAFKA_BOOTSTRAP_SERVERS` | `kafka:29092` | Kafka broker list |
| `JWT_SECRET_KEY` | (change me) | HMAC key for token signing |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Allowed origins |
| `LOG_LEVEL` | `INFO` | Logging level |

---

## API Documentation

### Auth

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/login` | Login with username/password |
| POST | `/auth/refresh` | Refresh access token |
| GET | `/auth/me` | Get current user info |

### Products (requires auth)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/products` | Create product |
| GET | `/api/v1/products` | List products |
| GET | `/api/v1/products/{id}` | Get product |
| PATCH | `/api/v1/products/{id}` | Update product |
| DELETE | `/api/v1/products/{id}` | Soft-delete product |

### Events

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/events` | Query event store |
| GET | `/api/v1/events/{id}` | Get event by ID |
| GET | `/api/v1/events/product/{aggregate_id}` | Get events for aggregate |

### Replay

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/products/{id}/state` | Current state |
| GET | `/api/v1/products/{id}/state/version/{v}` | State at version |
| GET | `/api/v1/products/{id}/state/time?timestamp=` | State at time |
| GET | `/api/v1/products/{id}/timeline` | Event timeline |
| GET | `/api/v1/products/{id}/compare?version_a=&version_b=` | Compare versions |

### Snapshots

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/snapshots/{aggregate_id}` | Create snapshot |
| GET | `/api/v1/snapshots/{aggregate_id}` | Get latest snapshot |
| GET | `/api/v1/snapshots/{aggregate_id}/history` | Snapshot history |
| GET | `/api/v1/snapshots/stats` | Snapshot statistics |

### Rollback

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/products/{id}/rollback/preview` | Preview rollback |
| POST | `/api/v1/products/{id}/rollback` | Execute rollback |
| POST | `/api/v1/products/{id}/rollback/time` | Rollback to timestamp |

### System

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/system/status` | System status |
| GET | `/system/metrics` | System metrics |
| GET | `/system/benchmark` | Performance benchmarks |
| GET | `/metrics` | Prometheus metrics |
| GET | `/` | Root welcome |

### Admin (requires admin role)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/outbox/stats` | Outbox statistics |
| POST | `/api/v1/outbox/cleanup` | Clean old messages |
| GET | `/api/v1/circuit-breakers` | Circuit breaker states |
| POST | `/api/v1/circuit-breakers/reset` | Reset circuit breakers |

---

## Benchmarks

| Operation | P50 | P95 | P99 | Notes |
|-----------|-----|-----|-----|-------|
| Health Check | 2ms | 5ms | 8ms | — |
| Create Product | 15ms | 45ms | 80ms | Includes outbox write |
| Replay (cached) | 3ms | 8ms | 15ms | Redis hit |
| Replay (snapshot) | 12ms | 35ms | 65ms | Snapshot-anchored |
| Replay (full) | 45ms | 120ms | 250ms | 10k events |
| Create Snapshot | 48ms | 115ms | 200ms | Depends on event count |
| Cache Stats | 3ms | 8ms | 12ms | — |

Run your own:
```bash
uv run python scripts/benchmark.py
```

---

## Running Tests

```bash
# All tests
uv run pytest

# With coverage
uv run pytest --cov=app --cov-report=term-missing

# Specific test file
uv run pytest tests/test_replay.py -v

# Integration tests
uv run pytest tests/test_integration.py -v
```

**Current coverage:** 416 passing tests covering unit, integration, and end-to-end scenarios.

---

## Project Structure

```
chronos/
├── app/                    # Python backend
│   ├── api/routes/         # API endpoints
│   ├── auth/               # JWT + RBAC
│   ├── circuit_breaker/    # Resilience pattern
│   ├── core/               # Config, DI, lifespan
│   ├── db/                 # Mongo, Redis managers
│   ├── kafka/              # Producer, consumer
│   ├── observability/      # Metrics, tracing, logging
│   ├── outbox/             # Transactional outbox
│   ├── replay/             # Replay engine
│   ├── snapshots/          # Snapshot engine
│   ├── rollback/           # Rollback engine
│   ├── services/           # Business logic
│   ├── repositories/       # Data access
│   └── main.py             # App factory
├── frontend/               # React + TypeScript dashboard
├── docs/                   # Documentation
│   ├── architecture/       # C4 + sequence diagrams
│   ├── api/                # API reference
│   ├── deployment/         # Deployment guide
│   ├── diagrams/           # Mermaid diagrams
│   └── benchmarks/         # Performance reports
├── scripts/                # Utility scripts
│   ├── seed_data.py        # Demo data
│   ├── benchmark.py        # Performance benchmark
│   ├── backup.py           # Data backup
│   └── load_test.py        # Load testing
├── tests/                  # 416 test suite
├── monitoring/             # Prometheus + Grafana config
├── docker/                 # Docker configurations
├── Dockerfile              # Multi-stage build
├── docker-compose.yml      # Dev environment
├── docker-compose.prod.yml # Production environment
├── Makefile                # Developer commands
├── pyproject.toml          # Python project config
└── .env.example            # Environment template
```

---

## Developer Commands

```bash
make up         # Start all services
make down       # Stop all services
make logs       # View logs
make test       # Run tests
make lint       # Lint check
make lint-fix   # Auto-fix lint issues
make seed       # Seed demo data
make benchmark  # Run benchmarks
make backup     # Backup data
make clean      # Clean artifacts
```

---

## Roadmap

| Release | Focus |
|---------|-------|
| **v0.2.0** ✅ | Event sourcing, CQRS, Outbox, Auth, Circuit Breakers |
| **v0.3.0** 🚧 | Orders, Users, Payments, Schema Registry |
| **v0.4.0** 📋 | Multi-tenancy, Kubernetes, GraphQL, EventStoreDB |
| **v1.0.0** 🎯 | Production hardening, compliance, event mesh |

See [full roadmap](docs/roadmap.md) for details.

---

## Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

---

## License

MIT License — see [LICENSE](LICENSE).

---

<div align="center">
  <sub>Built with ❤️ using FastAPI, Kafka, MongoDB, Redis, and React</sub>
</div>
