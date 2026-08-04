"""Role domain model.

Pure Python entity with no framework imports, mirroring the `hex` / `hex4w`
reference templates. It encapsulates the business invariants for a user role.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

RESERVED_NAMES = frozenset({"ADMIN", "ROOT", "SYSTEM"})


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


@dataclass(frozen=True)
class Role:
    name: str
    id: int | None = None
    created_at: datetime = field(default_factory=_utcnow_naive)

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("Role name cannot be blank")
        if len(self.name) > 100:
            raise ValueError("Role name cannot exceed 100 characters")

    @property
    def normalized_name(self) -> str:
        return self.name.strip().upper()

    def is_system_role(self) -> bool:
        return self.normalized_name.startswith("SYSTEM_") or self.normalized_name in RESERVED_NAMES

    def with_name(self, new_name: str) -> Role:
        return Role(
            id=self.id,
            name=new_name.strip().upper(),
            created_at=self.created_at,
        )

    @classmethod
    def create(cls, name: str) -> Role:
        return cls(name=name.strip().upper())
