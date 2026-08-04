"""Tests for the XDB ABC client adapter using a mock HTTP transport."""
from __future__ import annotations

import json as jsonlib

import httpx

from core.domain.models.abc import AbcRequest
from core.infrastructure.http.abc_web_client_adapter import (
    AbcDefaults,
    AbcWebClientAdapter,
)
from core.infrastructure.http.http_web_client_adapter import HttpWebClientAdapter


class _Handler:
    def __init__(self, responses: list[dict]) -> None:
        self.captured: dict = {}
        self._responses = responses

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.captured["method"] = request.method
        self.captured["path"] = request.url.path
        self.captured["json"] = jsonlib.loads(request.content)
        return httpx.Response(200, json=self._responses.pop(0))


class TestAbcWebClientAdapter:
    async def test_sheet_builds_find_request(self) -> None:
        handler = _Handler([{"ok": True, "status": 200, "total": 2, "data": [{"kit01": "1"}]}])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = AbcWebClientAdapter(
                HttpWebClientAdapter("https://xdb.test", client=client),
                defaults=AbcDefaults(default_from="xykit", default_some="sheet"),
            )
            response = await adapter.sheet(show="kit01,kit02", from_="xykit", some="sheet")
        assert handler.captured["method"] == "POST"
        assert handler.captured["path"] == "/abc"
        assert handler.captured["json"]["what"] == "find"
        assert handler.captured["json"]["from"] == "xykit"
        assert handler.captured["json"]["some"] == "sheet"
        assert handler.captured["json"]["show"] == "kit01,kit02"
        assert response.ok is True
        assert response.total == 2

    async def test_sheet_applies_defaults(self) -> None:
        handler = _Handler([{"ok": True}])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = AbcWebClientAdapter(
                HttpWebClientAdapter("https://xdb.test", client=client),
                defaults=AbcDefaults(default_from="xykit", default_some="sheet"),
            )
            await adapter.sheet()
        assert handler.captured["json"]["from"] == "xykit"
        assert handler.captured["json"]["some"] == "sheet"

    async def test_exec_routes_ask_to_what(self) -> None:
        handler = _Handler([{"ok": True}])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = AbcWebClientAdapter(
                HttpWebClientAdapter("https://xdb.test", client=client),
                defaults=AbcDefaults(),
            )
            await adapter.exec(AbcRequest(what="insert", from_="xykit", some="items", puts={"name": "x"}))
        assert handler.captured["json"]["what"] == "insert"
        assert handler.captured["json"]["puts"] == {"name": "x"}

    async def test_define_validates_spec(self) -> None:
        handler = _Handler([{"ok": True}])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = AbcWebClientAdapter(
                HttpWebClientAdapter("https://xdb.test", client=client),
                defaults=AbcDefaults(),
            )
            await adapter.define(AbcRequest(from_="xykit", some="items", puts="col=alias"))
        assert handler.captured["json"]["what"] == "define"

    async def test_define_rejects_bad_spec(self) -> None:
        handler = _Handler([{"ok": True}])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = AbcWebClientAdapter(
                HttpWebClientAdapter("https://xdb.test", client=client),
                defaults=AbcDefaults(),
            )
            try:
                await adapter.define(AbcRequest(from_="xykit", some="items", puts="bad spec"))
            except ValueError as error:
                assert "Invalid spec format" in str(error)
            else:
                raise AssertionError("expected ValueError")

    async def test_generic_ask_passes_through(self) -> None:
        handler = _Handler([{"ok": True}])
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = AbcWebClientAdapter(
                HttpWebClientAdapter("https://xdb.test", client=client),
                defaults=AbcDefaults(),
            )
            await adapter.exec(AbcRequest(what="whoami", call="whoami"))
        assert handler.captured["json"]["what"] == "whoami"
