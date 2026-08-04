"""Role application use case.

Orchestrates the domain service and translates domain models to DTOs.
Implements the `RoleServicePort` input port.
"""
from __future__ import annotations

from core.application.dto.base import RoleResponse
from core.application.mappers.mappers import RoleMapper
from core.domain.services.role_service import RoleService


class RoleUseCase:
    def __init__(self, role_service: RoleService, role_mapper: RoleMapper) -> None:
        self._service = role_service
        self._mapper = role_mapper

    async def create_role(self, name: str) -> RoleResponse:
        return self._mapper.to_response(await self._service.create_role(name))

    async def get_role_by_id(self, role_id: int) -> RoleResponse | None:
        role = await self._service.get_role_by_id(role_id)
        return self._mapper.to_response(role) if role else None

    async def update_role(self, role_id: int, new_name: str) -> RoleResponse:
        return self._mapper.to_response(await self._service.update_role(role_id, new_name))

    async def delete_role(self, role_id: int) -> None:
        await self._service.delete_role(role_id)

    async def get_all_roles(self) -> list[RoleResponse]:
        return self._mapper.to_response_list(await self._service.get_all_roles())

    async def search_roles(self, pattern: str) -> list[RoleResponse]:
        return self._mapper.to_response_list(await self._service.search_roles(pattern))

    async def get_role_count(self) -> int:
        return await self._service.get_role_count()
