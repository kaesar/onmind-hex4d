"""Object-store listing use case."""
from __future__ import annotations

from core.application.dto.base import StoreItemResponse
from core.application.mappers.mappers import StoreMapper
from core.domain.ports.out import StorePort


class StoreUseCase:
    def __init__(self, store_port: StorePort, store_mapper: StoreMapper) -> None:
        self._store = store_port
        self._mapper = store_mapper

    async def list_items(self, bucket: str) -> list[StoreItemResponse]:
        items = await self._store.list_items(bucket)
        return self._mapper.to_response_list(items)
