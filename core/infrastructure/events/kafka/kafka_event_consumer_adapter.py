"""Kafka consumer that polls commands and delegates to the script use case.

Used by the ``consume_kafka`` management command; mirrors the hex4w
KafkaEventConsumerAdapter (correlation-id result envelope).
"""
from __future__ import annotations

import logging

from aiokafka import AIOKafkaConsumer

from core.infrastructure.events.base import ScriptCommandProcessor

logger = logging.getLogger(__name__)


class KafkaEventConsumerAdapter:
    def __init__(
        self,
        bootstrap_servers: str,
        topic: str,
        group_id: str,
        processor: ScriptCommandProcessor,
    ) -> None:
        self._consumer = AIOKafkaConsumer(
            topic,
            bootstrap_servers=bootstrap_servers,
            group_id=group_id,
            value_deserializer=lambda v: v.decode("utf-8"),
            enable_auto_commit=True,
            auto_offset_reset="earliest",
        )
        self._processor = processor

    async def run(self) -> None:
        await self._consumer.start()
        try:
            async for message in self._consumer:
                logger.debug("Kafka message received: topic=%s offset=%s", message.topic, message.offset)
                await self._processor.process(message.value)
        finally:
            await self._consumer.stop()

    async def close(self) -> None:
        await self._consumer.stop()
