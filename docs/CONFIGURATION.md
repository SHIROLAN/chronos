# Chronos Production Configuration Guide

## Environment Profiles

Chronos supports multiple environment configurations via the `ENVIRONMENT` variable:

### Development (`.env.dev`)
```env
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
MONGO_URI=mongodb://localhost:27017
MONGO_DB=chronos
REDIS_HOST=localhost
REDIS_PORT=6379
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
CORS_ORIGINS=["http://localhost:3000","http://localhost:5173"]
RATE_LIMIT_DEFAULT=1000/minute
RATE_LIMIT_READ=5000/minute
RATE_LIMIT_MUTATION=500/minute
ENABLE_TRACING=true
OTEL_ENABLE_CONSOLE_EXPORT=true
JWT_SECRET_KEY=dev-secret-change-me
```

### Staging (`.env.staging`)
```env
ENVIRONMENT=staging
DEBUG=false
LOG_LEVEL=INFO
MONGO_URI=mongodb://mongo:27017
MONGO_DB=chronos_staging
REDIS_HOST=redis
REDIS_PORT=6379
KAFKA_BOOTSTRAP_SERVERS=kafka:9092
CORS_ORIGINS=["https://staging.chronos.dev"]
RATE_LIMIT_DEFAULT=200/minute
RATE_LIMIT_READ=2000/minute
RATE_LIMIT_MUTATION=200/minute
ENABLE_TRACING=true
OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317
JWT_SECRET_KEY=${STAGING_JWT_SECRET}
OUTBOX_POLL_INTERVAL=2.0
CIRCUIT_BREAKER_ENABLED=true
```

### Production (`.env.prod`)
```env
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING
MONGO_URI=${MONGO_URI}
MONGO_DB=chronos
REDIS_HOST=${REDIS_HOST}
REDIS_PORT=6379
KAFKA_BOOTSTRAP_SERVERS=${KAFKA_BOOTSTRAP_SERVERS}
CORS_ORIGINS=["https://chronos.dev"]
RATE_LIMIT_DEFAULT=100/minute
RATE_LIMIT_READ=1000/minute
RATE_LIMIT_MUTATION=100/minute
RATE_LIMIT_EXPENSIVE=10/minute
ENABLE_TRACING=true
OTEL_EXPORTER_OTLP_ENDPOINT=${OTEL_ENDPOINT}
ENABLE_PROMETHEUS=true
JWT_SECRET_KEY=${JWT_SECRET}
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=3
OUTBOX_POLL_INTERVAL=1.0
OUTBOX_BATCH_SIZE=100
CIRCUIT_BREAKER_ENABLED=true
MONGO_BACKUP_PATH=/var/chronos/backups
MONGO_BACKUP_RETENTION_DAYS=30
```

## Authentication

### Login
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

### Use Token
```bash
TOKEN="<access_token from login response>"
curl http://localhost:8000/api/v1/products \
  -H "Authorization: Bearer $TOKEN"
```

### Default Users
| Username | Password     | Role    |
|----------|-------------|---------|
| admin    | admin123    | admin   |
| auditor  | auditor123  | auditor |
| viewer   | viewer123   | viewer  |

### Role Permissions
| Permission           | Admin | Auditor | Viewer |
|---------------------|-------|---------|--------|
| products:read       | ✓     | ✓       | ✓      |
| products:write      | ✓     |         |        |
| products:delete     | ✓     |         |        |
| events:read         | ✓     | ✓       | ✓      |
| replay:read         | ✓     | ✓       | ✓      |
| rollback:execute    | ✓     |         |        |
| rollback:preview    | ✓     | ✓       |        |
| snapshots:read      | ✓     | ✓       |        |
| snapshots:create    | ✓     |         |        |
| system:read         | ✓     | ✓       | ✓      |
| system:admin        | ✓     |         |        |
| auth:manage         | ✓     |         |        |

## API Versioning

Both v1 and v2 endpoints are available:
- `GET /api/v1/products` - v1 API
- `GET /api/v2/products` - v2 API (same functionality, forward-compatible)

## Circuit Breakers

View circuit breaker status (admin only):
```bash
curl http://localhost:8000/api/v1/circuit-breakers \
  -H "Authorization: Bearer $TOKEN"
```

Reset all circuit breakers:
```bash
curl -X POST http://localhost:8000/api/v1/circuit-breakers/reset \
  -H "Authorization: Bearer $TOKEN"
```

## Outbox Pattern

View outbox stats (admin only):
```bash
curl http://localhost:8000/api/v1/outbox/stats \
  -H "Authorization: Bearer $TOKEN"
```

Cleanup old outbox messages:
```bash
curl -X POST "http://localhost:8000/api/v1/outbox/cleanup?days=7" \
  -H "Authorization: Bearer $TOKEN"
```

## Backup & Restore

### Create Backup
```bash
python scripts/backup_mongo.py --uri mongodb://localhost:27017 --database chronos
```

### List Backups
```bash
python scripts/restore_mongo.py --list
```

### Restore
```bash
python scripts/restore_mongo.py --backup-path ./backups/chronos_20240101_120000
```

### Cleanup Old Backups
```bash
python scripts/backup_mongo.py --cleanup --retention-days 30
```

## Load Testing

```bash
# Read load test
python scripts/load_test.py http://localhost:8000 read

# Write load test
python scripts/load_test.py http://localhost:8000 write
```

## Chaos Testing

```bash
python scripts/chaos_test.py http://localhost:8000
```

## Monitoring

- Prometheus: `http://localhost:9090/metrics`
- Grafana: `http://localhost:3000` (admin/admin)
- Jaeger: `http://localhost:16686`
- API Metrics: `http://localhost:8000/metrics`

## Docker Compose (Monitoring Stack)

```bash
docker-compose -f docker/monitoring/docker-compose.monitoring.yml up -d
```
