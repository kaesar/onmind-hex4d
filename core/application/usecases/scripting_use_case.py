"""Scripting use case: whitelist -> load source -> execute in sandbox -> map."""
from __future__ import annotations

from core.application.dto.base import ScriptResultResponse
from core.application.mappers.mappers import ScriptingMapper
from core.domain.models.script_whitelist import ScriptWhitelist
from core.domain.ports.out import ScriptingPort, ScriptSourcePort


class ScriptingUseCase:
    def __init__(
        self,
        script_source: ScriptSourcePort,
        scripting: ScriptingPort,
        scripting_mapper: ScriptingMapper,
        whitelist: ScriptWhitelist,
    ) -> None:
        self._source = script_source
        self._scripting = scripting
        self._mapper = scripting_mapper
        self._whitelist = whitelist

    async def execute_script(self, script_file_name: str) -> ScriptResultResponse:
        allowed = self._whitelist.require_allowed(script_file_name)
        source = await self._source.load_script(allowed)
        result = await self._scripting.execute_script(source)
        return self._mapper.to_response(result)
