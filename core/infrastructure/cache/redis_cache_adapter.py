"""Redis cache adapter using redis.asyncio."""
from __future__ import annotations

import logging

from redis.asyncio import Redis

from core.domain.ports.out import CachePort

logger = logging.getLogger(__name__)


class RedisCacheAdapter(CachePort):
    def __init__(self, client: Redis) -> None:
        self._client = client

    @classmethod
    def from_url(cls, url: str) -> RedisCacheAdapter:
        return cls(Redis.from_url(url, decode_responses=True))

    async def get(self, key: str) -> str | None:
        value = await self._client.get(key)
        logger.debug("Redis GET key=%s hit=%s", key, value is not None)
        return value

    async def set(self, key: str, value: str, ttl_seconds: int) -> None:
        await self._client.set(key, value, ex=ttl_seconds)
        logger.debug("Redis SET key=%s ttl=%ss", key, ttl_seconds)

    async def evict(self, key: str) -> None:
        await self._client.delete(key)
        logger.debug("Redis EVICT key=%s", key)
