"""Tests for the QuickJS scripting adapter."""
from __future__ import annotations

import pytest

from core.infrastructure.scripts.quickjs_scripting_adapter import QuickJsScriptingAdapter


@pytest.fixture
def adapter() -> QuickJsScriptingAdapter:
    return QuickJsScriptingAdapter()


class TestQuickJsScriptingAdapter:
    async def test_evaluates_expression(self, adapter: QuickJsScriptingAdapter) -> None:
        result = await adapter.execute_script("2 + 3")
        assert result.output == "5"
        assert result.error is None

    async def test_object_output(self, adapter: QuickJsScriptingAdapter) -> None:
        result = await adapter.execute_script("JSON.stringify({a: 1})")
        assert result.output == '{"a":1}'

    async def test_returns_error_on_exception(self, adapter: QuickJsScriptingAdapter) -> None:
        result = await adapter.execute_script("throw new Error('boom')")
        assert result.error is not None
        assert "boom" in result.error
