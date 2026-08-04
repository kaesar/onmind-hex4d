"""SQS event sender (producer) using aioboto3."""
from __future__ import annotations

import logging

import aioboto3

from core.domain.ports.out import EventPublisherPort

logger = logging.getLogger(__name__)


class SqsEventSenderAdapter(EventPublisherPort):
    def __init__(
        self,
        region: str,
        queue_url: str,
        endpoint_url: str | None = None,
        session: aioboto3.Session | None = None,
    ) -> None:
        self._region = region
        self._queue_url = queue_url
        self._endpoint_url = endpoint_url
        self._session = session or aioboto3.Session()

    def _client_kwargs(self) -> dict:
        kwargs = {"region_name": self._region}
        if self._endpoint_url:
            kwargs["endpoint_url"] = self._endpoint_url
        return kwargs

    async def publish(self, topic: str, key: str | None, payload: str) -> None:
        target_queue = topic if topic else self._queue_url
        logger.debug("SQS send queue=%s key=%s", target_queue, key)
        async with self._session.client("sqs", **self._client_kwargs()) as client:
            attrs = {}
            if key:
                attrs["key"] = {"StringValue": key, "DataType": "String"}
            await client.send_message(
                QueueUrl=target_queue,
                MessageBody=payload,
                MessageAttributes=attrs or None,
            )
