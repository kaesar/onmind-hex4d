"""SQS consumer that polls messages and delegates to the script use case.

Used by the ``consume_sqs`` management command; mirrors hex4w
SqsEventConsumerAdapter (long-polling, delete-on-success, result envelope).
"""
from __future__ import annotations

import asyncio
import logging

import aioboto3

from core.infrastructure.events.base import ScriptCommandProcessor

logger = logging.getLogger(__name__)


class SqsEventConsumerAdapter:
    def __init__(
        self,
        region: str,
        queue_url: str,
        processor: ScriptCommandProcessor,
        endpoint_url: str | None = None,
        poll_interval_ms: int = 1000,
        session: aioboto3.Session | None = None,
    ) -> None:
        self._region = region
        self._queue_url = queue_url
        self._processor = processor
        self._endpoint_url = endpoint_url
        self._poll_interval = poll_interval_ms / 1000
        self._session = session or aioboto3.Session()

    def _client_kwargs(self) -> dict:
        kwargs = {"region_name": self._region}
        if self._endpoint_url:
            kwargs["endpoint_url"] = self._endpoint_url
        return kwargs

    async def run(self) -> None:
        async with self._session.client("sqs", **self._client_kwargs()) as client:
            while True:
                response = await client.receive_message(
                    QueueUrl=self._queue_url,
                    MaxNumberOfMessages=10,
                    WaitTimeSeconds=5,
                    VisibilityTimeout=30,
                )
                messages = response.get("Messages", [])
                for message in messages:
                    logger.debug("SQS message received: id=%s", message.get("MessageId"))
                    try:
                        await self._processor.process(message["Body"])
                        await client.delete_message(
                            QueueUrl=self._queue_url,
                            ReceiptHandle=message["ReceiptHandle"],
                        )
                    except Exception as exc:
                        logger.error("SQS processing failed: %s", exc)
                await asyncio.sleep(self._poll_interval)
