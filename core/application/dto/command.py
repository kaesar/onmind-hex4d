"""Message command DTOs shared by inbound queue consumers."""
from __future__ import annotations

import msgspec


class ScriptCommand(msgspec.Struct, kw_only=True):
    script: str
    correlation_id: str = ""


class ScriptResultEnvelope(msgspec.Struct, kw_only=True):
    correlation_id: str
    output: str | None = None
    error: str | None = None
