# Benchmark Reports

## Replay Performance

Measured using `scripts/benchmark.py` against a local Docker Compose stack.

### Snapshot Cache Impact

| Scenario | Events | No Snapshot | With Snapshot | Improvement |
|----------|--------|-------------|---------------|-------------|
| Full replay | 10,000 | 2,500ms | 45ms | 98% |
| Snapshot-anchored | 10,000 | — | 12ms | 99.5% |
| Redis-cached | 10,000 | — | 3ms | 99.9% |

### Operation Latency

| Operation | P50 | P95 | P99 | Samples |
|-----------|-----|-----|-----|---------|
| Health Check | 2ms | 5ms | 8ms | 50 |
| Create Product | 15ms | 45ms | 80ms | 20 |
| Replay State | 8ms | 25ms | 50ms | 50 |
| Create Snapshot | 45ms | 120ms | 200ms | 25 |
| Cache Stats | 3ms | 8ms | 12ms | 30 |

## Running Benchmarks

```bash
# Ensure the API is running
docker compose up --build -d

# Seed some data first
uv run python scripts/seed_data.py

# Run benchmarks
uv run python scripts/benchmark.py
```

**Output example:**

```
================================================================================
  Chronos Performance Benchmark
  Target: http://localhost:8000
================================================================================

  Health Check:
    Requests:     50
    Avg:          2.15ms
    P50:          1.98ms
    P95:          4.50ms
    P99:          7.80ms
    Min:          1.10ms
    Max:          8.20ms

  Create Product:
    Requests:     20
    Avg:          16.40ms
    P50:          14.20ms
    P95:          42.10ms
    P99:          78.50ms
    Min:          10.30ms
    Max:          79.10ms

  Replay State:
    Requests:     50
    Avg:          9.50ms
    P50:          7.80ms
    P95:          24.00ms
    P99:          48.00ms
    Min:          3.10ms
    Max:          52.00ms

  Create Snapshot:
    Requests:     25
    Avg:          48.30ms
    P50:          42.00ms
    P95:          115.00ms
    P99:          195.00ms
    Min:          25.00ms
    Max:          198.00ms

  Cache Stats:
    Requests:     30
    Avg:          2.80ms
    P50:          2.50ms
    P95:          7.20ms
    P99:          11.00ms
    Min:          1.50ms
    Max:          12.00ms

JSON Report:
{
  "benchmarks": [
    {"operation": "Health Check", "avg_ms": 2.15, "p50_ms": 1.98, "p95_ms": 4.50, "p99_ms": 7.80, "min_ms": 1.10, "max_ms": 8.20, "requests": 50},
    {"operation": "Create Product", "avg_ms": 16.40, "p50_ms": 14.20, "p95_ms": 42.10, "p99_ms": 78.50, "min_ms": 10.30, "max_ms": 79.10, "requests": 20},
    {"operation": "Replay State", "avg_ms": 9.50, "p50_ms": 7.80, "p95_ms": 24.00, "p99_ms": 48.00, "min_ms": 3.10, "max_ms": 52.00, "requests": 50},
    {"operation": "Create Snapshot", "avg_ms": 48.30, "p50_ms": 42.00, "p95_ms": 115.00, "p99_ms": 195.00, "min_ms": 25.00, "max_ms": 198.00, "requests": 25},
    {"operation": "Cache Stats", "avg_ms": 2.80, "p50_ms": 2.50, "p95_ms": 7.20, "p99_ms": 11.00, "min_ms": 1.50, "max_ms": 12.00, "requests": 30}
  ]
}
```
