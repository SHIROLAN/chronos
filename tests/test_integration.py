"""Integration tests for API endpoints."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def mock_mongo():
    with patch("app.db.mongodb.mongo_manager") as m:
        m.ping = AsyncMock(return_value=True)
        m.database = MagicMock()
        yield m


@pytest.fixture
def mock_redis():
    with patch("app.db.redis.redis_manager") as r:
        r.ping = AsyncMock(return_value=True)
        yield r


@pytest.fixture
def mock_outbox():
    with patch("app.core.dependencies._outbox_service") as s:
        s.store_event = AsyncMock(return_value="msg-1")
        yield s


@pytest.mark.asyncio
async def test_root():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/")
        assert resp.status_code == 200
        assert "Chronos API is running" in resp.json()["message"]


@pytest.mark.asyncio
async def test_health_check(mock_mongo, mock_redis):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code in (200, 503)


@pytest.mark.asyncio
async def test_auth_login():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["user"]["role"] == "admin"


@pytest.mark.asyncio
async def test_auth_login_invalid():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/auth/login",
            json={"username": "admin", "password": "wrong"},
        )
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_auth_me():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        login_resp = await client.post(
            "/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        token = login_resp.json()["access_token"]
        me_resp = await client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_resp.status_code == 200
        assert me_resp.json()["user_id"] == "admin"


@pytest.mark.asyncio
async def test_auth_me_no_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/auth/me")
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_protected_outbox_requires_admin():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        login_resp = await client.post(
            "/auth/login",
            json={"username": "viewer", "password": "viewer123"},
        )
        token = login_resp.json()["access_token"]
        resp = await client.get(
            "/api/v1/outbox/stats",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 403


@pytest.mark.asyncio
async def test_api_v2_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v2/health")
        assert resp.status_code in (200, 503)


@pytest.mark.asyncio
async def test_security_headers():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/")
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "DENY"
        assert "X-XSS-Protection" in resp.headers
