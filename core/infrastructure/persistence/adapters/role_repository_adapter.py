"""Role repository adapter backed by Django's async ORM (SQLite by default)."""
from __future__ import annotations

import logging

from core.domain.models.role import Role
from core.domain.ports.out import RoleRepositoryPort
from core.infrastructure.persistence.entities.role_entity import RoleEntity
from core.infrastructure.persistence.mappers.role_entity_mapper import to_domain

logger = logging.getLogger(__name__)


class RoleRepositoryAdapter(RoleRepositoryPort):
    async def save(self, role: Role) -> Role:
        if role.id is None:
            entity = await RoleEntity.objects.acreate(name=role.name, created_at=role.created_at)
            return to_domain(entity)

        updated = await RoleEntity.objects.filter(pk=role.id).aupdate(name=role.name)
        if updated == 0:
            entity = await RoleEntity.objects.acreate(name=role.name, created_at=role.created_at)
            return to_domain(entity)
        entity = await RoleEntity.objects.aget(pk=role.id)
        return to_domain(entity)

    async def find_by_id(self, role_id: int) -> Role | None:
        try:
            entity = await RoleEntity.objects.aget(pk=role_id)
        except RoleEntity.DoesNotExist:
            return None
        return to_domain(entity)

    async def find_by_name(self, name: str) -> Role | None:
        try:
            entity = await RoleEntity.objects.aget(name=name)
        except RoleEntity.DoesNotExist:
            return None
        return to_domain(entity)

    async def find_all(self) -> list[Role]:
        return [to_domain(item) async for item in RoleEntity.objects.order_by("name")]

    async def find_by_name_containing(self, pattern: str) -> list[Role]:
        return [
            to_domain(item)
            async for item in RoleEntity.objects.filter(name__icontains=pattern)
        ]

    async def exists_by_name(self, name: str) -> bool:
        return await RoleEntity.objects.filter(name=name).aexists()

    async def delete_by_id(self, role_id: int) -> bool:
        deleted, _ = await RoleEntity.objects.filter(pk=role_id).adelete()
        return deleted > 0

    async def count(self) -> int:
        return await RoleEntity.objects.acount()
