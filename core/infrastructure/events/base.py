"""Shared message processing for inbound queue consumers.

Decodes a `ScriptCommand`, delegates to the execute-script use case and publishes
the result envelope back via `EventPublisherPort` — the same correlation-id flow
used by the hex4w Kafka/SQS/RabbitMQ consumers.
"""
from __future__ import annotations

import logging

import msgspec

from core.application.dto.command import ScriptCommand, ScriptResultEnvelope
from core.domain.ports.out import EventPublisherPort

logger = logging.getLogger(__name__)


class ScriptCommandProcessor:
    def __init__(
        self,
        execute_script,
        event_publisher: EventPublisherPort,
        results_topic: str,
    ) -> None:
        self._execute_script = execute_script
        self._publisher = event_publisher
        self._results_topic = results_topic

    async def process(self, payload: str) -> str | None:
        try:
            command = msgspec.json.decode(payload, type=ScriptCommand)
        except (msgspec.ValidationError, msgspec.DecodeError) as exc:
            logger.error("Failed to decode command: %s", exc)
            return None

        logger.debug("Processing script command: script=%s", command.script)
        try:
            result = await self._execute_script(command.script)
            envelope = ScriptResultEnvelope(
                correlation_id=command.correlation_id,
                output=result.output,
                error=result.error,
            )
        except Exception as exc:
            logger.error("Script execution failed: %s", exc)
            envelope = ScriptResultEnvelope(
                correlation_id=command.correlation_id,
                error=str(exc),
            )

        encoded = msgspec.json.encode(envelope).decode("utf-8")
        await self._publisher.publish(self._results_topic, command.correlation_id, encoded)
        return encoded
