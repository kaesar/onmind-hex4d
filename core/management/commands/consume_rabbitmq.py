"""Run the RabbitMQ consumer loop (profile: rabbitmq).

Example:
    DJANGO_SETTINGS_MODULE=config.settings.rabbitmq python manage.py consume_rabbitmq
"""
from __future__ import annotations

import asyncio
import logging

from aio_pika import ExchangeType, connect_robust
from django.conf import settings
from django.core.management.base import BaseCommand

from core.infrastructure.configuration.container import build_consumer_processor, get_container
from core.infrastructure.events.rabbitmq.rabbitmq_event_consumer_adapter import (
    RabbitMQEventConsumerAdapter,
)

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Consume script commands from a RabbitMQ queue and publish results back."

    async def _run(self, url: str, commands_queue: str, results_exchange: str) -> None:
        container = get_container()
        processor = build_consumer_processor(container)
        adapter = RabbitMQEventConsumerAdapter(processor)

        connection = await connect_robust(url)
        channel = await connection.channel()
        await channel.declare_exchange(results_exchange, ExchangeType.FANOUT, durable=True)
        queue = await channel.declare_queue(commands_queue, durable=True)
        await queue.bind(results_exchange, routing_key=commands_queue)

        await queue.consume(adapter.on_message)
        self.stdout.write(f"RabbitMQ consumer listening on queue '{commands_queue}'...")
        try:
            await asyncio.Future()
        finally:
            await connection.close()

    def handle(self, *args, **options) -> None:
        cfg = settings.HEX4D["rabbitmq"]
        asyncio.run(self._run(cfg["url"], cfg["commands_queue"], cfg["results_exchange"]))
