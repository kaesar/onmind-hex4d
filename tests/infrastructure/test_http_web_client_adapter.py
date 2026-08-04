"""Tests for the httpx-based WebClient adapter using a mock transport."""
from __future__ import annotations

import httpx

from core.infrastructure.http.http_web_client_adapter import HttpWebClientAdapter


class TestHttpWebClientAdapter:
    async def test_get_returns_result(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"ok": True, "path": request.url.path})

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            adapter = HttpWebClientAdapter("https://example.test", client=client)
            result = await adapter.get("/api/things", params={"q": "x"})
        assert result.status_code == 200
        assert "ok" in result.body

    async def test_post_sends_payload(self) -> None:
        import json as jsonlib

        captured: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            captured["method"] = request.method
            captured["json"] = jsonlib.loads(request.content)
            return httpx.Response(201, json={"created": True})

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            adapter = HttpWebClientAdapter("https://example.test", client=client)
            result = await adapter.post("/api/things", payload={"name": "x"})
        assert result.status_code == 201
        assert captured["method"] == "POST"
        assert captured["json"] == {"name": "x"}
