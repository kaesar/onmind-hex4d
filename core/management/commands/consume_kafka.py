"""Run the Kafka consumer loop (profile: kafka).

Example:
    DJANGO_SETTINGS_MODULE=config.settings.kafka python manage.py consume_kafka
"""
from __future__ import annotations

import asyncio
import logging

from django.conf import settings
from django.core.management.base import BaseCommand

from core.infrastructure.configuration.container import build_consumer_processor, get_container
from core.infrastructure.events.kafka.kafka_event_consumer_adapter import (
    KafkaEventConsumerAdapter,
)

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Consume script commands from Kafka and publish results back."

    def handle(self, *args, **options) -> None:
        cfg = settings.HEX4D["kafka"]
        container = get_container()
        processor = build_consumer_processor(container)
        consumer = KafkaEventConsumerAdapter(
            bootstrap_servers=cfg["bootstrap_servers"],
            topic=cfg["commands_topic"],
            group_id=cfg["group_id"],
            processor=processor,
        )
        asyncio.run(consumer.run())
