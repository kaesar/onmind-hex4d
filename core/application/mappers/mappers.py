"""Mappers between domain models and application DTOs."""
from __future__ import annotations

from core.application.dto.base import RoleResponse, ScriptResultResponse, StoreItemResponse
from core.domain.models.role import Role
from core.domain.models.script import ScriptResult
from core.domain.models.store import StoreItem


class RoleMapper:
    def to_response(self, role: Role) -> RoleResponse:
        if role.id is None:
            raise ValueError("Role id is required to build a response")
        return RoleResponse(
            id=role.id,
            name=role.name,
            created_at=role.created_at,
            is_system_role=role.is_system_role(),
        )

    def to_response_list(self, roles: list[Role]) -> list[RoleResponse]:
        return [self.to_response(role) for role in roles]


class ScriptingMapper:
    def to_response(self, result: ScriptResult) -> ScriptResultResponse:
        return ScriptResultResponse(output=result.output, error=result.error)


class StoreMapper:
    def to_response(self, item: StoreItem) -> StoreItemResponse:
        return StoreItemResponse(
            key=item.key,
            size=item.size,
            last_modified=item.last_modified,
            etag=item.etag,
        )

    def to_response_list(self, items: list[StoreItem]) -> list[StoreItemResponse]:
        return [self.to_response(item) for item in items]
