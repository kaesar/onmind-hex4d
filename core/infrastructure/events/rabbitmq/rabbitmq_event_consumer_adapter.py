"""RabbitMQ consumer using aio-pika. Used by the ``consume_rabbitmq`` command."""
from __future__ import annotations

import logging

from aio_pika import IncomingMessage

from core.infrastructure.events.base import ScriptCommandProcessor

logger = logging.getLogger(__name__)


class RabbitMQEventConsumerAdapter:
    def __init__(self, processor: ScriptCommandProcessor) -> None:
        self._processor = processor

    async def on_message(self, message: IncomingMessage) -> None:
        async with message.process():
            payload = message.body.decode("utf-8")
            logger.debug("RabbitMQ message received: routing_key=%s", message.routing_key)
            try:
                await self._processor.process(payload)
            except Exception as exc:
                logger.error("RabbitMQ processing failed: %s", exc)
