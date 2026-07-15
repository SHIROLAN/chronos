import random


def exponential_backoff(
    attempt: int,
    base_delay: float = 0.1,
    max_delay: float = 10.0,
    jitter: bool = True,
) -> float:
    delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
    if jitter:
        delay *= 0.5 + random.random() * 0.5
    return delay
