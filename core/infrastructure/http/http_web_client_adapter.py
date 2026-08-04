"""Async HTTP client adapter (WebClient equivalent) built on httpx."""
from __future__ import annotations

import logging

import httpx

from core.domain.ports.out import HttpPort, HttpResult

logger = logging.getLogger(__name__)


class HttpWebClientAdapter(HttpPort):
    def __init__(
        self,
        base_url: str,
        connect_timeout_ms: int = 5000,
        read_timeout_ms: int = 10000,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = httpx.Timeout(
            connect=connect_timeout_ms / 1000,
            read=read_timeout_ms / 1000,
            write=read_timeout_ms / 1000,
            pool=read_timeout_ms / 1000,
        )
        self._client = client

    async def _send(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
        params: dict | None = None,
        headers: dict | None = None,
    ) -> HttpResult:
        url = f"{self._base_url}/{path.lstrip('/')}"
        if self._client is not None:
            response = await self._client.request(method, url, json=payload, params=params, headers=headers)
        else:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.request(method, url, json=payload, params=params, headers=headers)
        logger.debug("HTTP %s %s -> %s", method, url, response.status_code)
        return HttpResult(status_code=response.status_code, body=response.text)

    async def get(self, path: str, params: dict | None = None, headers: dict | None = None) -> HttpResult:
        return await self._send("GET", path, params=params, headers=headers)

    async def post(self, path: str, payload: dict | None = None, headers: dict | None = None) -> HttpResult:
        return await self._send("POST", path, payload=payload, headers=headers)

    async def put(self, path: str, payload: dict | None = None, headers: dict | None = None) -> HttpResult:
        return await self._send("PUT", path, payload=payload, headers=headers)

    async def delete(self, path: str, headers: dict | None = None) -> HttpResult:
        return await self._send("DELETE", path, headers=headers)
