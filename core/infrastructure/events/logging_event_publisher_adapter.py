"""No-op event publisher for the default profile: logs events instead of sending."""
from __future__ import annotations

import logging

from core.domain.ports.out import EventPublisherPort

logger = logging.getLogger(__name__)


class LoggingEventPublisherAdapter(EventPublisherPort):
    async def publish(self, topic: str, key: str | None, payload: str) -> None:
        logger.info("EventPublisher[log] topic=%s key=%s payload=%s", topic, key, payload[:200])
