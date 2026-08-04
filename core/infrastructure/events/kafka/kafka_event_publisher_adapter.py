"""Kafka event publisher (producer) using aiokafka with lazy lifecycle."""
from __future__ import annotations

import logging

from aiokafka import AIOKafkaProducer

from core.domain.ports.out import EventPublisherPort

logger = logging.getLogger(__name__)


class KafkaEventPublisherAdapter(EventPublisherPort):
    def __init__(self, bootstrap_servers: str) -> None:
        self._bootstrap_servers = bootstrap_servers
        self._producer: AIOKafkaProducer | None = None

    async def _ensure_producer(self) -> AIOKafkaProducer:
        if self._producer is None:
            producer = AIOKafkaProducer(bootstrap_servers=self._bootstrap_servers)
            await producer.start()
            self._producer = producer
        return self._producer

    async def publish(self, topic: str, key: str | None, payload: str) -> None:
        producer = await self._ensure_producer()
        logger.debug("Kafka publish topic=%s key=%s", topic, key)
        await producer.send_and_wait(
            topic=topic,
            key=key.encode() if key else None,
            value=payload.encode(),
        )

    async def close(self) -> None:
        if self._producer is not None:
            await self._producer.stop()
            self._producer = None
