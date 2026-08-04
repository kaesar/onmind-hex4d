"""AWS Lambda invocation adapter using aioboto3."""
from __future__ import annotations

import logging

import aioboto3

from core.domain.ports.out import LambdaPort

logger = logging.getLogger(__name__)


class LambdaAdapter(LambdaPort):
    def __init__(self, region: str, endpoint_url: str | None = None) -> None:
        self._region = region
        self._endpoint_url = endpoint_url

    def _session(self) -> aioboto3.Session:
        kwargs = {"region_name": self._region}
        if self._endpoint_url:
            kwargs["endpoint_url"] = self._endpoint_url
        return aioboto3.Session(**kwargs)

    async def invoke(self, function_name: str, payload: str) -> str:
        async with self._session().client("lambda") as client:
            response = await client.invoke(
                FunctionName=function_name,
                Payload=payload.encode("utf-8"),
                InvocationType="RequestResponse",
            )
            result = await response["Payload"].read()
            decoded = result.decode("utf-8") if result else ""
            logger.debug("Lambda %s invoked (RequestResponse)", function_name)
            return decoded

    async def invoke_async(self, function_name: str, payload: str) -> None:
        async with self._session().client("lambda") as client:
            await client.invoke(
                FunctionName=function_name,
                Payload=payload.encode("utf-8"),
                InvocationType="Event",
            )
            logger.debug("Lambda %s invoked (Event)", function_name)
