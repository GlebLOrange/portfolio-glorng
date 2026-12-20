"""Unit tests for Redis concurrency slots (cross-worker semaphores)."""

from unittest.mock import patch

import pytest
from redis.exceptions import RedisError

import app.core.redis as redis_module
from app.core.redis_slots import release_slot, try_acquire_slot
from tests.conftest import FakeRedis


@pytest.mark.asyncio
async def test_try_acquire_slot_respects_limit(fake_redis: FakeRedis) -> None:
    redis_module._redis = fake_redis
    key = "slot:test"

    assert await try_acquire_slot(key, limit=2, ttl=60) is True
    assert await try_acquire_slot(key, limit=2, ttl=60) is True
    assert await try_acquire_slot(key, limit=2, ttl=60) is False
    assert fake_redis._store[key] == "2"


@pytest.mark.asyncio
async def test_release_slot_decrements_and_deletes(fake_redis: FakeRedis) -> None:
    redis_module._redis = fake_redis
    key = "slot:release"

    assert await try_acquire_slot(key, limit=2, ttl=60) is True
    assert await try_acquire_slot(key, limit=2, ttl=60) is True
    await release_slot(key)
    assert fake_redis._store[key] == "1"
    await release_slot(key)
    assert key not in fake_redis._store


@pytest.mark.asyncio
async def test_try_acquire_slot_returns_none_on_redis_error(
    fake_redis: FakeRedis,
) -> None:
    redis_module._redis = fake_redis

    with patch.object(fake_redis, "register_script", side_effect=RedisError("boom")):
        assert await try_acquire_slot("slot:err", limit=1, ttl=60) is None
