"""Loads script source from the scripts directory (classpath equivalent)."""
from __future__ import annotations

import logging
from pathlib import Path

from core.domain.ports.out import ScriptSourcePort

logger = logging.getLogger(__name__)


class FileScriptSourceAdapter(ScriptSourcePort):
    def __init__(self, location: str | Path) -> None:
        self._location = Path(location)

    async def load_script(self, file_name: str) -> str:
        # Defense in depth: reject path traversal even if the whitelist is bypassed.
        if ".." in file_name or "/" in file_name or "\\" in file_name:
            raise ValueError(f"Invalid script file name: {file_name}")

        path = self._location / file_name
        if not path.is_file():
            raise ValueError(f"Script file not found: {file_name}")

        return path.read_text(encoding="utf-8")
