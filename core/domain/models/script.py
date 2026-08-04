"""Result of a sandboxed script execution."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScriptResult:
    output: str | None = None
    stderr: str = ""
    error: str | None = None
