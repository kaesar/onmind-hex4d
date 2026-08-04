"""Tests for the Role domain model."""
from __future__ import annotations

import pytest

from core.domain.models.role import Role


class TestRole:
    def test_create_normalizes_name(self) -> None:
        role = Role.create("developer")
        assert role.name == "DEVELOPER"

    def test_rejects_blank_name(self) -> None:
        with pytest.raises(ValueError):
            Role(name="   ")

    def test_rejects_name_too_long(self) -> None:
        with pytest.raises(ValueError):
            Role(name="X" * 101)

    def test_system_role_reserved(self) -> None:
        assert Role.create("admin").is_system_role()
        assert Role.create("SYSTEM_X").is_system_role()

    def test_regular_role_not_system(self) -> None:
        assert not Role.create("developer").is_system_role()

    def test_with_name_keeps_id_and_created_at(self) -> None:
        original = Role(id=7, name="DEVELOPER", created_at=original_now())
        updated = original.with_name("senior")
        assert updated.id == 7
        assert updated.name == "SENIOR"
        assert updated.created_at == original.created_at


def original_now():
    from datetime import datetime

    return datetime(2026, 1, 1, 12, 0, 0)
