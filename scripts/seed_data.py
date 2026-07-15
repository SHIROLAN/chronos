#!/usr/bin/env python3
"""Seed Chronos with demo data for dashboard evaluation."""
import asyncio
import json
import random
import sys
from datetime import UTC, datetime, timedelta

import httpx

BASE_URL = "http://localhost:8000"
PRODUCT_CATEGORIES = ["electronics", "clothing", "books", "home", "sports", "food", "toys", "music"]
ADJECTIVES = ["Premium", "Classic", "Modern", "Ultra", "Pro", "Eco", "Smart", "Vintage"]
NOUNS = ["Widget", "Gadget", "Device", "Tool", "Kit", "Set", "Pack", "Bundle", "System", "Module"]

AUTH_HEADERS = {"Authorization": "Bearer PLACEHOLDER"}
AUTH_TOKEN = None


async def login():
    global AUTH_TOKEN
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10) as client:
        resp = await client.post("/auth/login", json={"username": "admin", "password": "admin123"})
        resp.raise_for_status()
        data = resp.json()
        AUTH_TOKEN = data["access_token"]
        print(f"Logged in as admin | Token: {AUTH_TOKEN[:20]}...")
        return AUTH_TOKEN


def headers():
    return {"Authorization": f"Bearer {AUTH_TOKEN}"}


async def create_product(client, idx):
    name = f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)} {idx}"
    payload = {
        "name": name,
        "description": f"A {random.choice(ADJECTIVES).lower()} {random.choice(NOUNS).lower()} for demonstration purposes.",
        "price": round(random.uniform(5.99, 499.99), 2),
        "stock": random.randint(0, 500),
        "category": random.choice(PRODUCT_CATEGORIES),
    }
    resp = await client.post("/api/v1/products", json=payload, headers=headers())
    if resp.status_code == 201:
        data = resp.json()
        print(f"  Created product: {data['product_id']} - {data['name']}")
        return data
    print(f"  Failed to create product {idx}: {resp.status_code}")
    return None


async def update_product(client, product_id: str, version: int):
    updates = {
        "price": round(random.uniform(1.0, 500.0), 2),
        "stock": random.randint(0, 1000),
        "description": f"Updated version {version}",
    }
    resp = await client.patch(f"/api/v1/products/{product_id}", json=updates, headers=headers())
    if resp.status_code == 200:
        data = resp.json()
        print(f"  Updated {product_id} to version {data.get('version', version + 1)}")
        return data
    return None


async def seed_demo():
    login()
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30) as client:
        print("\n=== Creating products ===")
        created_products = []
        for i in range(1, 11):
            product = await create_product(client, i)
            if product:
                created_products.append(product)
            await asyncio.sleep(0.05)

        print(f"\n=== Updating products ({len(created_products)} products) ===")
        for product in created_products[:5]:
            for v in range(1, 4):
                await update_product(client, product["product_id"], v)
                await asyncio.sleep(0.05)

        print(f"\n=== Deleting 2 products ===")
        for product in created_products[-2:]:
            resp = await client.delete(f"/api/v1/products/{product['product_id']}", headers=headers())
            if resp.status_code == 200:
                print(f"  Deleted {product['product_id']}")
            await asyncio.sleep(0.05)

        print(f"\n=== Replaying state for a product ===")
        if created_products:
            pid = created_products[0]["product_id"]
            resp = await client.get(f"/api/v1/products/{pid}/state", headers=headers())
            if resp.status_code == 200:
                data = resp.json()
                print(f"  State replay: version={data.get('state', {}).get('version', 'N/A')}")

        print(f"\n=== Creating snapshots ===")
        for product in created_products[:3]:
            resp = await client.post(f"/api/v1/snapshots/{product['product_id']}", headers=headers())
            if resp.status_code == 201:
                print(f"  Snapshot created for {product['product_id']}")

        print(f"\n=== Getting system status ===")
        resp = await client.get("/system/status", headers=headers())
        if resp.status_code == 200:
            status = resp.json()
            print(f"  Status: {status.get('status')}")
            print(f"  Uptime: {status.get('uptime_seconds', 0):.1f}s")

        print(f"\n=== Getting system metrics ===")
        resp = await client.get("/system/metrics", headers=headers())
        if resp.status_code == 200:
            metrics = resp.json()
            print(f"  Cache hit rate: {metrics.get('cache', {}).get('hit_rate', 'N/A')}")

        print(f"\n=== Getting benchmark data ===")
        resp = await client.get("/system/benchmark", headers=headers())
        if resp.status_code == 200:
            bm = resp.json()
            print(f"  Avg replay: {bm.get('average_replay_ms', 'N/A')}ms")
            print(f"  Avg snapshot: {bm.get('average_snapshot_ms', 'N/A')}ms")

        print(f"\n=== Seeding complete ===")


if __name__ == "__main__":
    asyncio.run(seed_demo())
