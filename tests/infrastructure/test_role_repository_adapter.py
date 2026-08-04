"""Tests for infrastructure adapters."""
from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


async def test_repository_crud():
    from core.domain.models.role import Role
    from core.infrastructure.persistence.adapters.role_repository_adapter import (
        RoleRepositoryAdapter,
    )

    repo = RoleRepositoryAdapter()

    saved = await repo.save(Role.create("developer"))
    assert saved.id is not None
    assert (await repo.find_by_id(saved.id)).name == "DEVELOPER"
    assert await repo.exists_by_name("DEVELOPER")

    updated = await repo.save(saved.with_name("senior"))
    assert updated.id == saved.id
    assert (await repo.find_by_id(saved.id)).name == "SENIOR"
    assert await repo.count() == 1

    assert (await repo.find_by_name_containing("SEN"))[0].name == "SENIOR"
    assert await repo.delete_by_id(saved.id)
    assert await repo.count() == 0
