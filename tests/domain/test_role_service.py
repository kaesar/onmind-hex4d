"""Tests for the RoleService domain service with fake ports."""
from __future__ import annotations

import pytest

from core.domain.exceptions.domain_errors import RoleAlreadyExists, RoleNotFound, SystemRole
from core.domain.services.role_service import RoleService
from tests.fakes import FakeNotification, FakeRoleRepository


class TestRoleService:
    @pytest.fixture
    def unit(self) -> tuple[RoleService, FakeRoleRepository, FakeNotification]:
        repository = FakeRoleRepository()
        notification = FakeNotification()
        return RoleService(repository, notification), repository, notification

    async def test_create_role(self, unit) -> None:
        service, _, notification = unit
        role = await service.create_role("developer")
        assert role.name == "DEVELOPER"
        assert role.id is not None
        assert notification.events == [f"created:{role.id}:DEVELOPER"]

    async def test_duplicate_role_raises(self, unit) -> None:
        service, _, _ = unit
        await service.create_role("developer")
        with pytest.raises(RoleAlreadyExists):
            await service.create_role("developer")

    async def test_unknown_role_update_raises(self, unit) -> None:
        service, _, _ = unit
        with pytest.raises(RoleNotFound):
            await service.update_role(999, "whatever")

    async def test_cannot_update_system_role(self, unit) -> None:
        service, _, _ = unit
        await service.create_role("admin")
        with pytest.raises(SystemRole):
            await service.update_role(1, "root")

    async def test_delete_role(self, unit) -> None:
        service, _, notification = unit
        role = await service.create_role("guest")
        await service.delete_role(role.id)
        assert await service.get_role_by_id(role.id) is None
        assert f"deleted:{role.id}" in notification.events

    async def test_search_requires_pattern(self, unit) -> None:
        service, _, _ = unit
        with pytest.raises(ValueError):
            await service.search_roles("   ")

    async def test_count(self, unit) -> None:
        service, _, _ = unit
        await service.create_role("a")
        await service.create_role("b")
        assert await service.get_role_count() == 2
