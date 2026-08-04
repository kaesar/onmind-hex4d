"""Shared test doubles implementing output ports with in-memory state."""
from __future__ import annotations

from core.domain.models.abc import AbcRequest, AbcResponse
from core.domain.models.role import Role
from core.domain.models.script import ScriptResult
from core.domain.models.store import StoreItem
from core.domain.ports.out import (
    AbcPort,
    CachePort,
    EmailPort,
    EventPublisherPort,
    LambdaPort,
    NotificationPort,
    RoleRepositoryPort,
    ScriptingPort,
    StorePort,
)


class FakeRoleRepository(RoleRepositoryPort):
    def __init__(self) -> None:
        self._roles: dict[int, Role] = {}
        self._next_id = 1

    async def save(self, role: Role) -> Role:
        if role.id is None:
            role = Role(id=self._next_id, name=role.name, created_at=role.created_at)
            self._next_id += 1
        else:
            current = self._roles[role.id]
            role = Role(id=role.id, name=role.name, created_at=current.created_at)
        self._roles[role.id] = role
        return role

    async def find_by_id(self, role_id: int) -> Role | None:
        return self._roles.get(role_id)

    async def find_by_name(self, name: str) -> Role | None:
        for role in self._roles.values():
            if role.name.upper() == name.upper():
                return role
        return None

    async def find_all(self) -> list[Role]:
        return list(self._roles.values())

    async def find_by_name_containing(self, pattern: str) -> list[Role]:
        return [r for r in self._roles.values() if pattern.upper() in r.name.upper()]

    async def exists_by_name(self, name: str) -> bool:
        return any(r.name.upper() == name.upper() for r in self._roles.values())

    async def delete_by_id(self, role_id: int) -> bool:
        return self._roles.pop(role_id, None) is not None

    async def count(self) -> int:
        return len(self._roles)


class FakeNotification(NotificationPort):
    def __init__(self) -> None:
        self.events: list[str] = []

    async def _record(self, event: str) -> None:
        self.events.append(event)

    async def notify_role_created(self, role: Role) -> None:
        await self._record(f"created:{role.id}:{role.name}")

    async def notify_role_updated(self, role: Role) -> None:
        await self._record(f"updated:{role.id}:{role.name}")

    async def notify_role_deleted(self, role_id: int) -> None:
        await self._record(f"deleted:{role_id}")


class RecordingEventPublisher(EventPublisherPort):
    def __init__(self) -> None:
        self.published: list[tuple[str, str | None, str]] = []

    async def publish(self, topic: str, key: str | None, payload: str) -> None:
        self.published.append((topic, key, payload))


class FakeCache(CachePort):
    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self._store.get(key)

    async def set(self, key: str, value: str, ttl_seconds: int) -> None:
        self._store[key] = value

    async def evict(self, key: str) -> None:
        self._store.pop(key, None)


class FakeEmail(EmailPort):
    def __init__(self) -> None:
        self.sent: list[tuple] = []

    async def send(self, to, subject, body, from_=None, cc=None):
        self.sent.append((to, subject, body, from_, cc))


class FakeStore(StorePort):
    def __init__(self, items: list[StoreItem] | None = None) -> None:
        self.items = items or []

    async def list_items(self, bucket: str) -> list[StoreItem]:
        return self.items


class FakeScripting(ScriptingPort):
    async def execute_script(self, script: str) -> ScriptResult:
        return ScriptResult(output=f"executed:{len(script)}")


class FakeLambda(LambdaPort):
    def __init__(self) -> None:
        self.invocations: list[tuple[str, str, bool]] = []
        self.response = '{"ok":true}'

    async def invoke(self, function_name: str, payload: str) -> str:
        self.invocations.append((function_name, payload, False))
        return self.response

    async def invoke_async(self, function_name: str, payload: str) -> None:
        self.invocations.append((function_name, payload, True))


class FakeAbc(AbcPort):
    def __init__(self, responses: list[AbcResponse] | None = None) -> None:
        self.responses = iter(responses or [AbcResponse(ok=True, status=200, message="OK", total=0, data=[])])
        self.calls: list[AbcRequest] = []

    def _next(self) -> AbcResponse:
        try:
            return next(self.responses)
        except StopIteration:
            return AbcResponse(ok=True, status=200, message="OK", total=0, data=[])

    async def sheet(self, show=None, from_=None, some=None) -> AbcResponse:
        self.calls.append(AbcRequest(what="find", from_=from_, some=some, show=show))
        return self._next()

    async def exec(self, request: AbcRequest) -> AbcResponse:
        self.calls.append(request)
        return self._next()
