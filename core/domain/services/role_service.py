"""Domain service orchestrating role operations through ports.

Contains the business logic (commands + queries). It implements the role use
case contract consumed by the application layer and depends only on output
ports and domain models.
"""
from __future__ import annotations

import logging

from core.domain.exceptions.domain_errors import RoleAlreadyExists, RoleNotFound, SystemRole
from core.domain.models.role import Role
from core.domain.ports.out import NotificationPort, RoleRepositoryPort

logger = logging.getLogger(__name__)


class RoleService:
    def __init__(
        self,
        role_repository: RoleRepositoryPort,
        notification: NotificationPort | None = None,
    ) -> None:
        self._repository = role_repository
        self._notification = notification

    # ---- Commands ----

    async def create_role(self, name: str) -> Role:
        normalized = name.strip().upper()
        if await self._repository.exists_by_name(normalized):
            raise RoleAlreadyExists(f"Role with name '{normalized}' already exists")

        role = Role.create(normalized)
        saved = await self._repository.save(role)
        await self._notify(self._notification.notify_role_created(saved)) if self._notification else None
        return saved

    async def update_role(self, role_id: int, new_name: str) -> Role:
        existing = await self._repository.find_by_id(role_id)
        if existing is None:
            raise RoleNotFound(f"Role with ID {role_id} not found")

        if existing.is_system_role():
            raise SystemRole(f"Cannot update system role: {existing.name}")

        normalized = new_name.strip().upper()
        conflicting = await self._repository.find_by_name(normalized)
        if conflicting is not None and conflicting.id != role_id:
            raise RoleAlreadyExists(f"Role with name '{normalized}' already exists")

        updated = existing.with_name(normalized)
        saved = await self._repository.save(updated)
        await self._notify(self._notification.notify_role_updated(saved)) if self._notification else None
        return saved

    async def delete_role(self, role_id: int) -> None:
        role = await self._repository.find_by_id(role_id)
        if role is None:
            raise RoleNotFound(f"Role with ID {role_id} not found")

        if role.is_system_role():
            raise SystemRole(f"Cannot delete system role: {role.name}")

        deleted = await self._repository.delete_by_id(role_id)
        if not deleted:
            raise RoleNotFound(f"Role with ID {role_id} could not be deleted")

        await self._notify(self._notification.notify_role_deleted(role_id)) if self._notification else None

    # ---- Queries ----

    async def get_role_by_id(self, role_id: int) -> Role | None:
        return await self._repository.find_by_id(role_id)

    async def get_role_by_name(self, name: str) -> Role | None:
        return await self._repository.find_by_name(name.strip().upper())

    async def get_all_roles(self) -> list[Role]:
        return await self._repository.find_all()

    async def search_roles(self, pattern: str) -> list[Role]:
        if not pattern or not pattern.strip():
            raise ValueError("Search pattern cannot be blank")
        return await self._repository.find_by_name_containing(pattern.strip())

    async def get_role_count(self) -> int:
        return await self._repository.count()

    async def role_exists(self, name: str) -> bool:
        return await self._repository.exists_by_name(name.strip().upper())

    # ---- Helpers ----

    async def _notify(self, coro) -> None:
        if self._notification is None:
            return
        try:
            await coro
        except Exception:
            logger.exception("Notification failed (non-fatal)")
