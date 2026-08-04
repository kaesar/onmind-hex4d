"""Run the SQS consumer loop (profile: sqs).

Example:
    DJANGO_SETTINGS_MODULE=config.settings.sqs python manage.py consume_sqs
"""
from __future__ import annotations

import asyncio
import logging

from django.conf import settings
from django.core.management.base import BaseCommand

from core.infrastructure.configuration.container import build_consumer_processor, get_container
from core.infrastructure.events.sqs.sqs_event_consumer_adapter import SqsEventConsumerAdapter

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Poll script commands from an SQS queue and publish results back."

    def handle(self, *args, **options) -> None:
        cfg = settings.HEX4D
        queue_url = cfg["sqs"]["queue_url"] or "http://localhost:4566/000000000000/hex4d-commands"
        container = get_container()
        processor = build_consumer_processor(container)
        consumer = SqsEventConsumerAdapter(
            region=cfg["s3"]["region"],
            queue_url=queue_url,
            processor=processor,
            endpoint_url=cfg["s3"]["endpoint_url"],
        )
        asyncio.run(consumer.run())
