#!/usr/bin/env python3
"""Benchmark Chronos performance for key operations."""
import asyncio
import json
import statistics
import time
from dataclasses import dataclass, field

import httpx

BASE_URL = "http://localhost:8000"


@dataclass
class BenchmarkResult:
    operation: str
    samples: list[float] = field(default_factory=list)

    def record(self, duration_ms: float):
        self.samples.append(duration_ms)

    @property
    def avg_ms(self) -> float:
        return statistics.mean(self.samples) if self.samples else 0.0

    @property
    def p50_ms(self) -> float:
        if not self.samples:
            return 0.0
        return statistics.median(self.samples)

    @property
    def p95_ms(self) -> float:
        if not self.samples:
            return 0.0
        sorted_s = sorted(self.samples)
        idx = int(len(sorted_s) * 0.95)
        return sorted_s[min(idx, len(sorted_s) - 1)]

    @property
    def p99_ms(self) -> float:
        if not self.samples:
            return 0.0
        sorted_s = sorted(self.samples)
        idx = int(len(sorted_s) * 0.99)
        return sorted_s[min(idx, len(sorted_s) - 1)]

    @property
    def min_ms(self) -> float:
        return min(self.samples) if self.samples else 0.0

    @property
    def max_ms(self) -> float:
        return max(self.samples) if self.samples else 0.0

    @property
    def total_requests(self) -> int:
        return len(self.samples)


async def benchmark_replay(client: httpx.AsyncClient) -> BenchmarkResult:
    result = BenchmarkResult("Replay State")
    products = await client.get("/api/v1/products")
    product_list = products.json() if products.status_code == 200 else []
    for product in product_list[:5]:
        pid = product.get("product_id", "")
        if not pid:
            continue
        for _ in range(10):
            start = time.perf_counter()
            resp = await client.get(f"/api/v1/products/{pid}/state")
            elapsed = (time.perf_counter() - start) * 1000
            if resp.status_code == 200:
                result.record(elapsed)
    return result


async def benchmark_create_product(client: httpx.AsyncClient, token: str) -> BenchmarkResult:
    result = BenchmarkResult("Create Product")
    headers = {"Authorization": f"Bearer {token}"}
    for i in range(20):
        payload = {
            "name": f"Benchmark Product {i}",
            "description": "Benchmark test",
            "price": 19.99,
            "stock": 100,
            "category": "benchmark",
        }
        start = time.perf_counter()
        resp = await client.post("/api/v1/products", json=payload, headers=headers)
        elapsed = (time.perf_counter() - start) * 1000
        if resp.status_code == 201:
            result.record(elapsed)
    return result


async def benchmark_snapshot(client: httpx.AsyncClient, token: str) -> BenchmarkResult:
    result = BenchmarkResult("Create Snapshot")
    headers = {"Authorization": f"Bearer {token}"}
    products = await client.get("/api/v1/products")
    product_list = products.json() if products.status_code == 200 else []
    for product in product_list[:5]:
        pid = product.get("product_id", "")
        if not pid:
            continue
        for _ in range(5):
            start = time.perf_counter()
            resp = await client.post(f"/api/v1/snapshots/{pid}", headers=headers)
            elapsed = (time.perf_counter() - start) * 1000
            if resp.status_code == 201:
                result.record(elapsed)
    return result


async def benchmark_cache(client: httpx.AsyncClient) -> BenchmarkResult:
    result = BenchmarkResult("Cache Stats")
    for _ in range(30):
        start = time.perf_counter()
        resp = await client.get("/api/v1/cache/stats")
        elapsed = (time.perf_counter() - start) * 1000
        if resp.status_code == 200:
            result.record(elapsed)
    return result


async def benchmark_health(client: httpx.AsyncClient) -> BenchmarkResult:
    result = BenchmarkResult("Health Check")
    for _ in range(50):
        start = time.perf_counter()
        resp = await client.get("/health")
        elapsed = (time.perf_counter() - start) * 1000
        if resp.status_code == 200:
            result.record(elapsed)
    return result


async def run_benchmarks():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30) as client:
        login_resp = await client.post("/auth/login", json={"username": "admin", "password": "admin123"})
        token = login_resp.json().get("access_token", "")

        print(f"{'='*80}")
        print(f"  Chronos Performance Benchmark")
        print(f"  Target: {BASE_URL}")
        print(f"{'='*80}\n")

        benchmarks = [
            await benchmark_health(client),
            await benchmark_cache(client),
            await benchmark_create_product(client, token),
            await benchmark_replay(client),
            await benchmark_snapshot(client, token),
        ]

        for result in benchmarks:
            print(f"  {result.operation}:")
            print(f"    Requests:     {result.total_requests}")
            print(f"    Avg:          {result.avg_ms:.2f}ms")
            print(f"    P50:          {result.p50_ms:.2f}ms")
            print(f"    P95:          {result.p95_ms:.2f}ms")
            print(f"    P99:          {result.p99_ms:.2f}ms")
            print(f"    Min:          {result.min_ms:.2f}ms")
            print(f"    Max:          {result.max_ms:.2f}ms")

        print(f"\n{'='*80}")
        print(f"  Benchmark Complete")
        print(f"{'='*80}")

        report = {"benchmarks": [{"operation": r.operation, "avg_ms": round(r.avg_ms, 2), "p50_ms": round(r.p50_ms, 2), "p95_ms": round(r.p95_ms, 2), "p99_ms": round(r.p99_ms, 2), "min_ms": round(r.min_ms, 2), "max_ms": round(r.max_ms, 2), "requests": r.total_requests} for r in benchmarks]}
        print(f"\nJSON Report:\n{json.dumps(report, indent=2)}")


if __name__ == "__main__":
    asyncio.run(run_benchmarks())
