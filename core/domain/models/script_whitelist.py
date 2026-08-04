"""Whitelist of script file names allowed to run in the sandbox."""
from __future__ import annotations

from dataclasses import dataclass, field

from core.domain.exceptions.domain_errors import ScriptNotAllowed


@dataclass(frozen=True)
class ScriptWhitelist:
    allowed: frozenset[str] = field(default_factory=frozenset)

    def require_allowed(self, file_name: str) -> str:
        normalized = file_name.strip().lstrip("./")
        if normalized not in self.allowed:
            raise ScriptNotAllowed(f"Script '{file_name}' is not allowed")
        return normalized

    def is_allowed(self, file_name: str) -> bool:
        return file_name.strip().lstrip("./") in self.allowed
