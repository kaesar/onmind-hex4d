"""Input (driving) ports — contracts consumed by inbound adapters (BoltAPI, queues).

Mirrors hex4w application/ports/in traits: the application layer exposes these
Protocols and the composition root wires concrete use cases to them.
"""
from __future__ import annotations

from typing import Protocol

from core.application.dto.base import (
    RoleResponse,
    ScriptResultResponse,
    SendEmailRequest,
    StoreItemResponse,
)


class RoleServicePort(Protocol):
    """Role command/query contract."""

    async def create_role(self, name: str) -> RoleResponse: ...

    async def get_role_by_id(self, role_id: int) -> RoleResponse | None: ...

    async def update_role(self, role_id: int, new_name: str) -> RoleResponse: ...

    async def delete_role(self, role_id: int) -> None: ...

    async def get_all_roles(self) -> list[RoleResponse]: ...

    async def search_roles(self, pattern: str) -> list[RoleResponse]: ...

    async def get_role_count(self) -> int: ...


class ExecuteScriptPort(Protocol):
    async def execute_script(self, script_file_name: str) -> ScriptResultResponse: ...


class SendEmailPort(Protocol):
    async def send_email(self, request: SendEmailRequest) -> None: ...


class ListStorePort(Protocol):
    async def list_items(self, bucket: str) -> list[StoreItemResponse]: ...


class AbcSheetPort(Protocol):
    """XDB ABC sheet queries (backed by the GraphQL resolver / use case)."""

    async def sheet(
        self, show: str | None = None, from_: str | None = None, some: str | None = None
    ) -> dict: ...

    async def sheets(self, requests: list) -> list[dict]: ...
