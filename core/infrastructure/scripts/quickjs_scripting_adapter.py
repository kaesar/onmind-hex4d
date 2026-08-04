"""QuickJS sandboxed script runner.

Uses the `quickjs` wheel (QuickJS engine bound via C FFI). Scripts run in an
`asyncio.to_thread` call since the engine is CPU-bound and each execution gets a
fresh isolated `Context` (no host objects exposed), acting as the sandbox —
mirroring the GraalJsAdapter in hex4w.
"""
from __future__ import annotations

import asyncio
import logging

from core.domain.models.script import ScriptResult
from core.domain.ports.out import ScriptingPort

logger = logging.getLogger(__name__)


class QuickJsScriptingAdapter(ScriptingPort):
    async def execute_script(self, script: str) -> ScriptResult:
        result = await asyncio.to_thread(self._execute_sandboxed, script)
        return result

    def _execute_sandboxed(self, script: str) -> ScriptResult:
        try:
            from quickjs import Context
        except Exception as exc:  # pragma: no cover
            return ScriptResult(error=f"QuickJS engine unavailable: {exc}")

        try:
            context = Context()
            value = context.eval(script)
            output = None if value is None else str(value)
            return ScriptResult(output=output, error=None)
        except Exception as exc:
            logger.warning("Script execution error: %s", exc)
            return ScriptResult(output=None, error=str(exc))
