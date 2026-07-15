import pytest

from app.retry.backoff import exponential_backoff
from app.retry.retry_policy import RetryPolicy


def test_exponential_backoff_increases():
    d1 = exponential_backoff(1, base_delay=1.0, max_delay=10.0, jitter=False)
    d2 = exponential_backoff(2, base_delay=1.0, max_delay=10.0, jitter=False)
    d3 = exponential_backoff(3, base_delay=1.0, max_delay=10.0, jitter=False)
    assert d1 == 1.0
    assert d2 == 2.0
    assert d3 == 4.0


def test_exponential_backoff_max_delay():
    d = exponential_backoff(10, base_delay=1.0, max_delay=10.0, jitter=False)
    assert d == 10.0


def test_exponential_backoff_jitter():
    values = {
        exponential_backoff(1, base_delay=1.0, max_delay=10.0, jitter=True)
        for _ in range(100)
    }
    assert all(0.5 <= v <= 1.0 for v in values)


@pytest.mark.asyncio
async def test_retry_policy_succeeds():
    policy = RetryPolicy(max_retries=3, base_delay=0.01, jitter=False)

    async def succeed():
        return "ok"

    result = await policy.execute(succeed)
    assert result == "ok"


@pytest.mark.asyncio
async def test_retry_policy_retries_then_succeeds():
    policy = RetryPolicy(max_retries=3, base_delay=0.01, jitter=False)
    call_count = 0

    async def maybe_fail():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise ValueError("transient error")
        return "ok"

    result = await policy.execute(maybe_fail)
    assert result == "ok"
    assert call_count == 3


@pytest.mark.asyncio
async def test_retry_policy_exhausted():
    policy = RetryPolicy(max_retries=2, base_delay=0.01, jitter=False)

    async def always_fail():
        raise ValueError("permanent error")

    with pytest.raises(ValueError, match="permanent error"):
        await policy.execute(always_fail)
