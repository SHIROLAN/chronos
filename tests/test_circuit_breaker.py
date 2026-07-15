"""Tests for Circuit Breaker."""
import asyncio
from unittest.mock import AsyncMock

import pytest

from app.circuit_breaker.breaker import (
    CircuitBreaker,
    CircuitBreakerError,
    CircuitBreakerRegistry,
    CircuitState,
)


class TestCircuitBreaker:
    def test_initial_state(self):
        cb = CircuitBreaker("test", failure_threshold=3)
        assert cb.state == CircuitState.CLOSED
        assert cb._failure_count == 0

    @pytest.mark.asyncio
    async def test_success_stays_closed(self):
        cb = CircuitBreaker("test", failure_threshold=3)
        op = AsyncMock(return_value="ok")
        result = await cb.execute(op)
        assert result == "ok"
        assert cb.state == CircuitState.CLOSED

    @pytest.mark.asyncio
    async def test_failures_open_circuit(self):
        cb = CircuitBreaker("test", failure_threshold=3)
        op = AsyncMock(side_effect=RuntimeError("fail"))
        for _ in range(3):
            with pytest.raises(RuntimeError):
                await cb.execute(op)
        assert cb.state == CircuitState.OPEN

    @pytest.mark.asyncio
    async def test_open_circuit_rejects(self):
        cb = CircuitBreaker("test", failure_threshold=2, recovery_timeout=100)
        op = AsyncMock(side_effect=RuntimeError("fail"))
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await cb.execute(op)
        with pytest.raises(CircuitBreakerError):
            await cb.execute(AsyncMock())

    @pytest.mark.asyncio
    async def test_half_open_after_recovery(self):
        cb = CircuitBreaker("test", failure_threshold=2, recovery_timeout=0.01)
        op = AsyncMock(side_effect=RuntimeError("fail"))
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await cb.execute(op)
        assert cb._state == CircuitState.OPEN
        await asyncio.sleep(0.02)
        assert cb.state == CircuitState.HALF_OPEN

    @pytest.mark.asyncio
    async def test_half_open_success_closes(self):
        cb = CircuitBreaker(
            "test", failure_threshold=2, recovery_timeout=0.01,
            success_threshold=1,
        )
        op_fail = AsyncMock(side_effect=RuntimeError("fail"))
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await cb.execute(op_fail)
        await asyncio.sleep(0.02)
        op_ok = AsyncMock(return_value="ok")
        await cb.execute(op_ok)
        assert cb.state == CircuitState.CLOSED

    @pytest.mark.asyncio
    async def test_half_open_failure_reopens(self):
        cb = CircuitBreaker(
            "test", failure_threshold=2, recovery_timeout=0.01,
        )
        op_fail = AsyncMock(side_effect=RuntimeError("fail"))
        for _ in range(2):
            with pytest.raises(RuntimeError):
                await cb.execute(op_fail)
        await asyncio.sleep(0.02)
        with pytest.raises(RuntimeError):
            await cb.execute(op_fail)
        assert cb.state == CircuitState.OPEN

    def test_reset(self):
        cb = CircuitBreaker("test", failure_threshold=2)
        cb._failure_count = 5
        cb._state = CircuitState.OPEN
        cb.reset()
        assert cb.state == CircuitState.CLOSED
        assert cb._failure_count == 0

    def test_get_info(self):
        cb = CircuitBreaker("test", failure_threshold=5, recovery_timeout=30.0)
        info = cb.get_info()
        assert info["name"] == "test"
        assert info["state"] == "closed"
        assert info["failure_threshold"] == 5
        assert info["recovery_timeout"] == 30.0


class TestCircuitBreakerRegistry:
    def test_get_or_create(self):
        reg = CircuitBreakerRegistry()
        cb1 = reg.get_or_create("test", failure_threshold=3)
        cb2 = reg.get_or_create("test")
        assert cb1 is cb2
        assert cb1.failure_threshold == 3

    def test_get_all(self):
        reg = CircuitBreakerRegistry()
        reg.get_or_create("a")
        reg.get_or_create("b")
        all_cb = reg.get_all()
        assert len(all_cb) == 2
        names = {cb["name"] for cb in all_cb}
        assert names == {"a", "b"}

    def test_reset_all(self):
        reg = CircuitBreakerRegistry()
        cb = reg.get_or_create("test")
        cb._failure_count = 10
        cb._state = CircuitState.OPEN
        reg.reset_all()
        assert cb.state == CircuitState.CLOSED
