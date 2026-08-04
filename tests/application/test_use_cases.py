"""Tests for application-layer use cases and mappers."""
from __future__ import annotations

import pytest

from core.application.mappers.mappers import RoleMapper, StoreMapper
from core.application.usecases.email_use_case import SendEmailUseCase
from core.application.usecases.role_use_case import RoleUseCase
from core.application.usecases.store_use_case import StoreUseCase
from core.domain.models.role import Role
from core.domain.models.store import StoreItem
from core.domain.ports.out import ScriptSourcePort
from core.domain.services.role_service import RoleService
from tests.fakes import FakeEmail, FakeRoleRepository, FakeScripting, FakeStore


class TestRoleMapper:
    def test_to_response(self) -> None:
        role = Role(id=1, name="ADMIN", created_at=now())
        response = RoleMapper().to_response(role)
        assert response.id == 1
        assert response.is_system_role is True

    def test_to_response_requires_id(self) -> None:
        with pytest.raises(ValueError):
            RoleMapper().to_response(Role(name="NO_ID"))


class TestRoleUseCase:
    @pytest.fixture
    def use_case(self) -> RoleUseCase:
        return RoleUseCase(RoleService(FakeRoleRepository(), None), RoleMapper())

    async def test_create_and_get(self, use_case: RoleUseCase) -> None:
        response = await use_case.create_role("developer")
        fetched = await use_case.get_role_by_id(response.id)
        assert fetched is not None
        assert fetched.name == "DEVELOPER"

    async def test_missing_role_returns_none(self, use_case: RoleUseCase) -> None:
        assert await use_case.get_role_by_id(999) is None


class TestScriptingUseCase:
    class FakeSource(ScriptSourcePort):
        async def load_script(self, file_name: str) -> str:
            return "return 1 + 1"

    @pytest.fixture
    def use_case(self):
        from core.application.usecases.scripting_use_case import ScriptingUseCase
        from core.domain.models.script_whitelist import ScriptWhitelist

        return ScriptingUseCase(
            script_source=self.FakeSource(),
            scripting=FakeScripting(),
            scripting_mapper=__import__("core.application.mappers.mappers", fromlist=["ScriptingMapper"]).ScriptingMapper(),
            whitelist=ScriptWhitelist(allowed=frozenset({"calc.js"})),
        )

    async def test_executes_whitelisted_script(self, use_case) -> None:
        result = await use_case.execute_script("calc.js")
        assert result.error is None

    async def test_rejects_unknown_script(self, use_case) -> None:
        from core.domain.exceptions.domain_errors import ScriptNotAllowed

        with pytest.raises(ScriptNotAllowed):
            await use_case.execute_script("evil.js")


class TestStoreUseCase:
    @pytest.fixture
    def use_case(self) -> StoreUseCase:
        items = [StoreItem(key="a.txt", size=10)]
        return StoreUseCase(FakeStore(items), StoreMapper())

    async def test_lists_items(self, use_case: StoreUseCase) -> None:
        result = await use_case.list_items("bucket")
        assert len(result) == 1
        assert result[0].key == "a.txt"


class TestEmailUseCase:
    async def test_sends_email(self) -> None:
        from core.application.dto.base import SendEmailRequest

        email = FakeEmail()
        use_case = SendEmailUseCase(email)
        await use_case.send_email(SendEmailRequest(to="a@b.com", subject="hi", body="body"))
        assert email.sent[0][0] == "a@b.com"


def now():
    from datetime import datetime

    return datetime(2026, 1, 1, 12, 0, 0)
