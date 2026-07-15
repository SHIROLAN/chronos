#!/usr/bin/env python3
"""Chaos testing script for Chronos resilience testing."""
import asyncio
import json
import random
import signal
import sys
import time

import httpx


class ChaosTestRunner:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results: list[dict] = []
        self._running = True

    def stop(self, *args):
        self._running = False

    async def test_service_degradation(self):
        print("TEST: Service Degradation (MongoDB down simulation)")
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5.0) as client:
            successes = 0
            failures = 0
            for _ in range(20):
                try:
                    resp = await client.get("/api/v1/products")
                    if resp.status_code == 200:
                        successes += 1
                    else:
                        failures += 1
                except Exception:
                    failures += 1
                await asyncio.sleep(0.1)

            result = {
                "test": "service_degradation",
                "successes": successes,
                "failures": failures,
                "resilience_score": round(successes / max(successes + failures, 1) * 100, 2),
            }
            self.results.append(result)
            print(f"  Resilience score: {result['resilience_score']}%")

    async def test_rapid_requests(self):
        print("TEST: Rapid Request Burst (100 concurrent)")
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5.0) as client:
            async def single_request():
                try:
                    resp = await client.get("/api/v1/products")
                    return resp.status_code < 500
                except Exception:
                    return False

            tasks = [single_request() for _ in range(100)]
            results = await asyncio.gather(*tasks)
            success_count = sum(results)

            result = {
                "test": "rapid_request_burst",
                "total": 100,
                "successful": success_count,
                "error_rate": round((100 - success_count) / 100 * 100, 2),
            }
            self.results.append(result)
            print(f"  Error rate: {result['error_rate']}%")

    async def test_concurrent_writes(self):
        print("TEST: Concurrent Write Contention (20 simultaneous creates)")
        async with httpx.AsyncClient(base_url=self.base_url, timeout=10.0) as client:
            async def create_product(i: int):
                payload = {
                    "name": f"Chaos Product {i}-{random.randint(1000,9999)}",
                    "description": "Chaos test",
                    "price": round(random.uniform(1, 100), 2),
                    "stock": random.randint(0, 1000),
                    "category": "chaos-test",
                }
                try:
                    resp = await client.post("/api/v1/products", json=payload)
                    return resp.status_code
                except Exception:
                    return 0

            tasks = [create_product(i) for i in range(20)]
            status_codes = await asyncio.gather(*tasks)
            success_count = sum(1 for s in status_codes if s in (200, 201))

            result = {
                "test": "concurrent_writes",
                "total": 20,
                "successful": success_count,
                "status_codes": {str(s): status_codes.count(s) for s in set(status_codes)},
            }
            self.results.append(result)
            print(f"  Success: {success_count}/20")

    async def test_health_under_load(self):
        print("TEST: Health Check Under Load")
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5.0) as client:
            healthy = 0
            unhealthy = 0
            for _ in range(50):
                try:
                    resp = await client.get("/health")
                    if resp.status_code == 200:
                        healthy += 1
                    else:
                        unhealthy += 1
                except Exception:
                    unhealthy += 1
                await asyncio.sleep(0.05)

            result = {
                "test": "health_under_load",
                "healthy": healthy,
                "unhealthy": unhealthy,
                "availability": round(healthy / max(healthy + unhealthy, 1) * 100, 2),
            }
            self.results.append(result)
            print(f"  Availability: {result['availability']}%")

    async def test_auth_resilience(self):
        print("TEST: Auth Endpoint Resilience")
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5.0) as client:
            login_success = 0
            login_fail = 0
            for _ in range(30):
                creds = random.choice([
                    {"username": "admin", "password": "admin123"},
                    {"username": "wrong", "password": "wrong"},
                ])
                try:
                    resp = await client.post("/auth/login", json=creds)
                    if resp.status_code == 200:
                        login_success += 1
                    elif resp.status_code == 401:
                        login_fail += 1
                except Exception:
                    login_fail += 1
                await asyncio.sleep(0.05)

            result = {
                "test": "auth_resilience",
                "successful_logins": login_success,
                "rejected_logins": login_fail,
            }
            self.results.append(result)
            print(f"  Logins: {login_success} success, {login_fail} rejected")

    async def test_circuit_breaker_endpoints(self):
        print("TEST: Circuit Breaker & Outbox Admin Endpoints")
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5.0) as client:
            login = await client.post(
                "/auth/login",
                json={"username": "admin", "password": "admin123"},
            )
            token = login.json().get("access_token", "")
            headers = {"Authorization": f"Bearer {token}"}

            cb_resp = await client.get(
                "/api/v1/circuit-breakers",
                headers=headers,
            )
            outbox_resp = await client.get(
                "/api/v1/outbox/stats",
                headers=headers,
            )

            result = {
                "test": "admin_endpoints",
                "circuit_breakers": cb_resp.status_code,
                "outbox_stats": outbox_resp.status_code,
            }
            self.results.append(result)
            print(f"  CB: {cb_resp.status_code}, Outbox: {outbox_resp.status_code}")

    async def run_all(self):
        signal.signal(signal.SIGINT, self.stop)

        print(f"\n{'='*60}")
        print(f"Chronos Chaos Testing Suite")
        print(f"Target: {self.base_url}")
        print(f"{'='*60}\n")

        start = time.time()
        await self.test_service_degradation()
        await self.test_rapid_requests()
        await self.test_concurrent_writes()
        await self.test_health_under_load()
        await self.test_auth_resilience()
        await self.test_circuit_breaker_endpoints()
        elapsed = time.time() - start

        print(f"\n{'='*60}")
        print(f"All tests completed in {elapsed:.2f}s")
        print(json.dumps(self.results, indent=2))
        print(f"{'='*60}")


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    runner = ChaosTestRunner(base)
    asyncio.run(runner.run_all())
