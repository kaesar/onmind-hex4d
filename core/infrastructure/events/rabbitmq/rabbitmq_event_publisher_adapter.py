"""RabbitMQ event publisher (producer) using aio-pika with lazy lifecycle."""
from __future__ import annotations

import logging

from aio_pika import ExchangeType, Message, connect_robust

from core.domain.ports.out import EventPublisherPort

logger = logging.getLogger(__name__)


class RabbitMQEventPublisherAdapter(EventPublisherPort):
    def __init__(self, url: str, exchange_name: str) -> None:
        self._url = url
        self._exchange_name = exchange_name
        self._connection = None
        self._exchange = None

    async def _ensure_exchange(self):
        if self._exchange is None:
            self._connection = await connect_robust(self._url)
            channel = await self._connection.channel()
            self._exchange = await channel.declare_exchange(
                self._exchange_name,
                ExchangeType.FANOUT,
                durable=True,
            )
        return self._exchange

    async def publish(self, topic: str, key: str | None, payload: str) -> None:
        exchange = await self._ensure_exchange()
        routing_key = key if topic else (topic or "")
        logger.debug("RabbitMQ publish exchange=%s routing_key=%s", self._exchange_name, routing_key)
        message = Message(body=payload.encode("utf-8"), correlation_id=key)
        await exchange.publish(message, routing_key=routing_key)

    async def close(self) -> None:
        if self._connection is not None:
            await self._connection.close()
            self._connection = None
            self._exchange = None
