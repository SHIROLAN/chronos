#!/usr/bin/env python3
"""Unified backup utility for Chronos data."""
import argparse
import asyncio
import json
import os
import sys
from datetime import UTC, datetime

import httpx

BASE_URL = "http://localhost:8000"
BACKUP_DIR = os.environ.get("MONGO_BACKUP_PATH", "./backups")


async def login():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10) as client:
        resp = await client.post("/auth/login", json={"username": "admin", "password": "admin123"})
        resp.raise_for_status()
        return resp.json()["access_token"]


async def backup_products(token: str) -> dict:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30) as client:
        headers = {"Authorization": f"Bearer {token}"}
        resp = await client.get("/api/v1/products", headers=headers)
        if resp.status_code == 200:
            products = resp.json()
            ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
            path = os.path.join(BACKUP_DIR, f"products_{ts}.json")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                json.dump({"timestamp": ts, "count": len(products), "data": products}, f, indent=2, default=str)
            print(f"Products backup: {path} ({len(products)} products)")
            return {"path": path, "count": len(products)}
    return {"path": "", "count": 0}


async def backup_events(token: str) -> dict:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=60) as client:
        headers = {"Authorization": f"Bearer {token}"}
        resp = await client.get("/api/v1/events", params={"limit": 1000}, headers=headers)
        if resp.status_code == 200:
            events = resp.json()
            ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
            path = os.path.join(BACKUP_DIR, f"events_{ts}.json")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                json.dump({"timestamp": ts, "count": len(events), "data": events}, f, indent=2, default=str)
            print(f"Events backup: {path} ({len(events)} events)")
            return {"path": path, "count": len(events)}
    return {"path": "", "count": 0}


async def backup_snapshots(token: str) -> dict:
    snapshots = []
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30) as client:
        headers = {"Authorization": f"Bearer {token}"}
        products_resp = await client.get("/api/v1/products", headers=headers)
        if products_resp.status_code == 200:
            for product in products_resp.json():
                pid = product.get("product_id", "")
                if pid:
                    snap_resp = await client.get(f"/api/v1/snapshots/{pid}", headers=headers)
                    if snap_resp.status_code == 200:
                        snapshots.append(snap_resp.json())

    ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    path = os.path.join(BACKUP_DIR, f"snapshots_{ts}.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"timestamp": ts, "count": len(snapshots), "data": snapshots}, f, indent=2, default=str)
    print(f"Snapshots backup: {path} ({len(snapshots)} snapshots)")
    return {"path": path, "count": len(snapshots)}


async def do_backup():
    print(f"Chronos Backup Utility\n  Target: {BASE_URL}\n  Output: {BACKUP_DIR}\n")
    try:
        token = await login()
        results = await asyncio.gather(backup_products(token), backup_events(token), backup_snapshots(token))
        total = sum(r["count"] for r in results)
        print(f"\nBackup complete: {total} total items backed up")
    except httpx.RequestError as e:
        print(f"Backup failed: cannot connect to {BASE_URL} - {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chronos Backup Utility")
    parser.add_argument("--url", default=BASE_URL, help="API base URL")
    args = parser.parse_args()
    BASE_URL = args.url
    asyncio.run(do_backup())
