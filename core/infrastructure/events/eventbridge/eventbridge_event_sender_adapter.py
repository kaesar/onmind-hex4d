"""Amazon EventBridge event sender using aioboto3 (put_events)."""
from __future__ import annotations

import json
import logging

import aioboto3

from core.domain.ports.out import EventPublisherPort

logger = logging.getLogger(__name__)


class EventBridgeEventSenderAdapter(EventPublisherPort):
    def __init__(
        self,
        region: str,
        bus_name: str,
        endpoint_url: str | None = None,
        session: aioboto3.Session | None = None,
    ) -> None:
        self._region = region
        self._bus_name = bus_name
        self._endpoint_url = endpoint_url
        self._session = session or aioboto3.Session()

    def _client_kwargs(self) -> dict:
        kwargs = {"region_name": self._region}
        if self._endpoint_url:
            kwargs["endpoint_url"] = self._endpoint_url
        return kwargs

    async def publish(self, topic: str, key: str | None, payload: str) -> None:
        bus = topic if topic else self._bus_name
        logger.debug("EventBridge put_events bus=%s key=%s", bus, key)
        detail = {
            "key": key,
            "payload": json.loads(payload) if payload else None,
        }
        async with self._session.client("events", **self._client_kwargs()) as client:
            await client.put_events(
                Entries=[
                    {
                        "EventBusName": bus,
                        "Source": "hex4d.application",
                        "DetailType": "ScriptExecution",
                        "Detail": json.dumps(detail),
                    }
                ]
            )
