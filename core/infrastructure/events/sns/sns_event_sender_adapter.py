"""SNS event sender (publisher) using aioboto3."""
from __future__ import annotations

import logging

import aioboto3

from core.domain.ports.out import EventPublisherPort

logger = logging.getLogger(__name__)


class SnsEventSenderAdapter(EventPublisherPort):
    def __init__(
        self,
        region: str,
        topic_arn: str,
        endpoint_url: str | None = None,
        session: aioboto3.Session | None = None,
    ) -> None:
        self._region = region
        self._topic_arn = topic_arn
        self._endpoint_url = endpoint_url
        self._session = session or aioboto3.Session()

    def _client_kwargs(self) -> dict:
        kwargs = {"region_name": self._region}
        if self._endpoint_url:
            kwargs["endpoint_url"] = self._endpoint_url
        return kwargs

    async def publish(self, topic: str, key: str | None, payload: str) -> None:
        target = topic if topic else self._topic_arn
        logger.debug("SNS publish topic=%s key=%s", target, key)
        async with self._session.client("sns", **self._client_kwargs()) as client:
            message_attrs = {}
            if key:
                message_attrs["key"] = {"DataType": "String", "StringValue": key}
            await client.publish(
                TopicArn=target,
                Message=payload,
                MessageAttributes=message_attrs or None,
            )
