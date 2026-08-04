"""Tests for the script command processor shared by queue consumers."""
from __future__ import annotations

import msgspec

from core.application.dto.command import ScriptCommand, ScriptResultEnvelope
from core.infrastructure.events.base import ScriptCommandProcessor
from tests.fakes import FakeScripting, RecordingEventPublisher


class TestScriptCommandProcessor:
    async def test_processes_and_publishes_result(self) -> None:
        publisher = RecordingEventPublisher()
        processor = ScriptCommandProcessor(
            execute_script=FakeScripting().execute_script,
            event_publisher=publisher,
            results_topic="hex4d.results",
        )
        payload = msgspec.json.encode(ScriptCommand(script="hello.js", correlation_id="c1")).decode()

        encoded = await processor.process(payload)

        assert publisher.published[0][0] == "hex4d.results"
        envelope = msgspec.json.decode(publisher.published[0][2], type=ScriptResultEnvelope)
        assert envelope.correlation_id == "c1"
        assert encoded is not None

    async def test_bad_payload_returns_none(self) -> None:
        publisher = RecordingEventPublisher()
        processor = ScriptCommandProcessor(
            execute_script=FakeScripting().execute_script,
            event_publisher=publisher,
            results_topic="hex4d.results",
        )
        assert await processor.process("{not json") is None
        assert publisher.published == []
