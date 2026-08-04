"""XDB ABC sheet use case (mirrors hex4w ``AbcSheetUseCase``).

Implements the ``AbcSheetPort`` input port: single ``sheet`` query and a
``sheets`` batch query that fans out in parallel.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from core.domain.ports.out import AbcPort


@dataclass(frozen=True)
class SheetRequest:
    show: str | None = None
    from_: str | None = None
    some: str | None = None


class AbcSheetUseCase:
    def __init__(self, abc_port: AbcPort) -> None:
        self._abc = abc_port

    async def sheet(
        self, show: str | None = None, from_: str | None = None, some: str | None = None
    ) -> dict[str, Any]:
        return (await self._abc.sheet(show, from_, some)).to_dict()

    async def sheets(self, requests: list[SheetRequest]) -> list[dict[str, Any]]:
        results = await asyncio.gather(
            *(self.sheet(req.show, req.from_, req.some) for req in requests)
        )
        return list(results)


__all__ = ["AbcSheetUseCase", "SheetRequest"]
