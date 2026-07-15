#!/usr/bin/env python3
"""Load testing script using httpx for Chronos API."""
import asyncio
import statistics
import time
from dataclasses import dataclass, field

import httpx


@dataclass
class LoadTestResult:
    total_requests: int = 0
    successful: int = 0
    failed: int = 0
    latencies: list[float] = field(default_factory=list)
    errors: dict[str, int] = field(default_factory=dict)

    @property
    def avg_latency_ms(self) -> float:
        return statistics.mean(self.latencies) * 1000 if self.latencies else 0

    @property
    def p95_latency_ms(self) -> float:
        if not self.latencies:
            return 0
        sorted_lat = sorted(self.latencies)
        idx = int(len(sorted_lat) * 0.95)
        return sorted_lat[min(idx, len(sorted_lat) - 1)] * 1000

    @property
    def p99_latency_ms(self) -> float:
        if not self.latencies:
            return 0
        sorted_lat = sorted(self.latencies)
        idx = int(len(sorted_lat) * 0.99)
        return sorted_lat[min(idx, len(sorted_lat) - 1)] * 1000

    @property
    def rps(self) -> float:
        if not self.latencies:
            return 0
        return self.total_requests / max(sum(self.latencies), 0.001)

    def summary(self) -> dict:
        return {
            "total_requests": self.total_requests,
            "successful": self.successful,
            "failed": self.failed,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "p95_latency_ms": round(self.p95_latency_ms, 2),
            "p99_latency_ms": round(self.p99_latency_ms, 2),
            "requests_per_second": round(self.rps, 2),
            "error_breakdown": self.errors,
        }


async def run_load_test(
    base_url: str = "http://localhost:8000",
    concurrent: int = 50,
    duration_seconds: int = 30,
    endpoint: str = "/api/v1/products",
) -> LoadTestResult:
    result = LoadTestResult()
    stop_time = time.time() + duration_seconds

    async with httpx.AsyncClient(base_url=base_url, timeout=5.0) as client:
        async def make_request():
            result.total_requests += 1
            start = time.time()
            try:
                resp = await client.get(endpoint)
                elapsed = time.time() - start
                result.latencies.append(elapsed)
                if resp.status_code < 400:
                    result.successful += 1
                else:
                    result.failed += 1
                    key = f"http_{resp.status_code}"
                    result.errors[key] = result.errors.get(key, 0) + 1
            except Exception as e:
                elapsed = time.time() - start
                result.latencies.append(elapsed)
                result.failed += 1
                key = type(e).__name__
                result.errors[key] = result.errors.get(key, 0) + 1

        while time.time() < stop_time:
            tasks = [make_request() for _ in range(concurrent)]
            await asyncio.gather(*tasks)
            await asyncio.sleep(0.1)

    return result


async def run_write_load_test(
    base_url: str = "http://localhost:8000",
    concurrent: int = 10,
    duration_seconds: int = 30,
) -> LoadTestResult:
    result = LoadTestResult()
    stop_time = time.time() + duration_seconds
    counter = 0

    async with httpx.AsyncClient(base_url=base_url, timeout=10.0) as client:
        async def create_product():
            nonlocal counter
            counter += 1
            result.total_requests += 1
            payload = {
                "name": f"LoadTest Product {counter}",
                "description": "Load test product",
                "price": 9.99 + (counter % 100),
                "stock": 100,
                "category": "load-test",
            }
            start = time.time()
            try:
                resp = await client.post("/api/v1/products", json=payload)
                elapsed = time.time() - start
                result.latencies.append(elapsed)
                if resp.status_code < 400:
                    result.successful += 1
                else:
                    result.failed += 1
                    key = f"http_{resp.status_code}"
                    result.errors[key] = result.errors.get(key, 0) + 1
            except Exception as e:
                elapsed = time.time() - start
                result.latencies.append(elapsed)
                result.failed += 1
                key = type(e).__name__
                result.errors[key] = result.errors.get(key, 0) + 1

        while time.time() < stop_time:
            tasks = [create_product() for _ in range(concurrent)]
            await asyncio.gather(*tasks)
            await asyncio.sleep(0.5)

    return result


if __name__ == "__main__":
    import json
    import sys

    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    test_type = sys.argv[2] if len(sys.argv) > 2 else "read"

    print(f"Starting {test_type} load test against {base}")

    async def main():
        if test_type == "write":
            result = await run_write_load_test(base_url=base)
        else:
            result = await run_load_test(base_url=base)
        print(json.dumps(result.summary(), indent=2))

    asyncio.run(main())
