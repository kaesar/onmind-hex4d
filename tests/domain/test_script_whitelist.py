"""Tests for the script whitelist domain model."""
from __future__ import annotations

import pytest

from core.domain.exceptions.domain_errors import ScriptNotAllowed
from core.domain.models.script_whitelist import ScriptWhitelist


class TestScriptWhitelist:
    @pytest.fixture
    def whitelist(self) -> ScriptWhitelist:
        return ScriptWhitelist(allowed=frozenset({"hello.js", "example.js"}))

    def test_allows_known_script(self, whitelist: ScriptWhitelist) -> None:
        assert whitelist.require_allowed("hello.js") == "hello.js"

    def test_strips_leading_dotslash(self, whitelist: ScriptWhitelist) -> None:
        assert whitelist.require_allowed("./example.js") == "example.js"

    def test_rejects_unknown_script(self, whitelist: ScriptWhitelist) -> None:
        with pytest.raises(ScriptNotAllowed):
            whitelist.require_allowed("evil.js")

    def test_is_allowed(self, whitelist: ScriptWhitelist) -> None:
        assert whitelist.is_allowed("hello.js")
        assert not whitelist.is_allowed("evil.js")
