"""Data transfer objects shared by the application layer.

DTOs are `msgspec.Struct`s so they serialize natively in Django-Bolt (msgspec
powers the response encoding) and validate request bodies.
"""
from __future__ import annotations

from datetime import datetime

import msgspec

# ---- Role ----

class CreateRoleRequest(msgspec.Struct, kw_only=True):
    name: str


class UpdateRoleRequest(msgspec.Struct, kw_only=True):
    name: str


class RoleResponse(msgspec.Struct, kw_only=True, frozen=True):
    id: int
    name: str
    created_at: datetime
    is_system_role: bool


# ---- Scripts ----

class ExecuteScriptRequest(msgspec.Struct, kw_only=True):
    script: str


class ScriptResultResponse(msgspec.Struct, kw_only=True, frozen=True):
    script: str | None = None
    output: str | None = None
    error: str | None = None


# ---- Store ----

class ListStoreRequest(msgspec.Struct, kw_only=True):
    bucket: str = ""


class StoreItemResponse(msgspec.Struct, kw_only=True, frozen=True):
    key: str
    size: int
    last_modified: datetime | None = None
    etag: str | None = None


# ---- Email ----

class SendEmailRequest(msgspec.Struct, kw_only=True):
    to: str
    subject: str
    body: str
    from_: str | None = None
    cc: list[str] | None = None
