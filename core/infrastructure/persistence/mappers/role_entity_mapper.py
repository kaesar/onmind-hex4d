"""Mappers between domain Role and persistence RoleEntity."""
from __future__ import annotations

from core.domain.models.role import Role
from core.infrastructure.persistence.entities.role_entity import RoleEntity


def to_domain(entity: RoleEntity) -> Role:
    return Role(
        id=entity.id,
        name=entity.name,
        created_at=entity.created_at.replace(tzinfo=None)
        if entity.created_at and entity.created_at.tzinfo is not None
        else entity.created_at,
    )


def to_entity(role: Role) -> RoleEntity:
    return RoleEntity(name=role.name, created_at=role.created_at)
