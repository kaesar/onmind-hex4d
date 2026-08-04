"""Default NotificationPort implementation that logs lifecycle events.

A real application can swap this for email, push, or an EventPublisher-backed
adapter via the composition root.
"""
from __future__ import annotations

import logging

from core.domain.models.role import Role
from core.domain.ports.out import NotificationPort

logger = logging.getLogger(__name__)


class LoggingNotificationAdapter(NotificationPort):
    async def notify_role_created(self, role: Role) -> None:
        logger.info("Role created notification: %s (id=%s) at %s", role.name, role.id, role.created_at)

    async def notify_role_updated(self, role: Role) -> None:
        logger.info("Role updated notification: %s (id=%s)", role.name, role.id)

    async def notify_role_deleted(self, role_id: int) -> None:
        logger.info("Role deleted notification: id=%s", role_id)
