"""Rate limiting: foydalanuvchi bo‘yicha qat’iy oynali (fixed window) hisoblagich.

Production’da Redis (bir nechta bot/API nusxasi o‘rtasida umumiy), development va
testlarda xotiradagi implementatsiya ishlatiladi.
"""

from __future__ import annotations

import time
from typing import Protocol

from redis.asyncio import Redis


class RateLimiter(Protocol):
    async def hit(self, key: str) -> int:
        """Hisoblagichni oshiradi va joriy oynadagi qiymatni qaytaradi."""
        ...

    @property
    def limit(self) -> int: ...


class MemoryRateLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        self._limit = limit
        self._window = window_seconds
        self._buckets: dict[str, tuple[int, int]] = {}

    @property
    def limit(self) -> int:
        return self._limit

    async def hit(self, key: str) -> int:
        window_id = int(time.monotonic() // self._window)
        current_window, count = self._buckets.get(key, (window_id, 0))
        if current_window != window_id:
            count = 0
        count += 1
        self._buckets[key] = (window_id, count)
        if len(self._buckets) > 50_000:  # xotira o‘sib ketmasligi uchun
            self._buckets = {k: v for k, v in self._buckets.items() if v[0] == window_id}
        return count


class RedisRateLimiter:
    def __init__(self, redis: Redis, limit: int, window_seconds: int) -> None:
        self._redis = redis
        self._limit = limit
        self._window = window_seconds

    @property
    def limit(self) -> int:
        return self._limit

    async def hit(self, key: str) -> int:
        window_id = int(time.time() // self._window)
        redis_key = f"rl:{key}:{window_id}"
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.incr(redis_key)
            pipe.expire(redis_key, self._window + 1)
            count, _ = await pipe.execute()
        return int(count)
