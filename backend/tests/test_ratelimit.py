from __future__ import annotations

from typing import Any

import pytest
from aiogram.types import Update
from redis.asyncio import Redis

from marifa.bot.middlewares.throttling import ThrottlingMiddleware
from marifa.infra.ratelimit import MemoryRateLimiter, RedisRateLimiter


async def test_memory_limiter_counts_per_key() -> None:
    limiter = MemoryRateLimiter(limit=3, window_seconds=60)
    assert [await limiter.hit("a") for _ in range(4)] == [1, 2, 3, 4]
    assert await limiter.hit("b") == 1


async def test_redis_limiter() -> None:
    redis = Redis.from_url("redis://localhost:6379/15")
    try:
        await redis.ping()
    except Exception:
        pytest.skip("Redis mavjud emas")
    try:
        await redis.flushdb()
        limiter = RedisRateLimiter(redis, limit=2, window_seconds=60)
        assert [await limiter.hit("u1") for _ in range(3)] == [1, 2, 3]
        assert await limiter.hit("u2") == 1
    finally:
        await redis.flushdb()
        await redis.aclose()


async def test_throttling_middleware_drops_flood() -> None:
    middleware = ThrottlingMiddleware(MemoryRateLimiter(limit=2, window_seconds=60))
    handled: list[int] = []

    async def handler(event: Any, data: dict[str, Any]) -> str:
        handled.append(event.update_id)
        return "ok"

    class TgUser:
        id = 1

    update = Update.model_validate({"update_id": 1})
    data = {"event_from_user": TgUser()}
    results = [await middleware(handler, update, data) for _ in range(4)]
    assert results == ["ok", "ok", None, None]
    assert len(handled) == 2
