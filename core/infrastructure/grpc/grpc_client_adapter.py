"""Async gRPC client adapter built on grpcio.aio.

Template scaffold for invoking a remote gRPC service generically. Production
use typically replaces the ``request_serializer``/``response_deserializer`` with
protobuf-generated codecs for the actual service contract; the default pairing
below demonstrates the pattern with JSON for quick local testing.
"""
from __future__ import annotations

import logging

import grpc
from core.domain.ports.out import GrpcClientPort

logger = logging.getLogger(__name__)


def _json_serializer(obj: dict) -> bytes:
    import json

    return json.dumps(obj).encode("utf-8")


def _json_deserializer(data: bytes) -> str:
    return data.decode("utf-8")


class GrpcClientAdapter(GrpcClientPort):
    def __init__(
        self,
        default_target: str,
        request_serializer=None,
        response_deserializer=None,
    ) -> None:
        self._default_target = default_target
        self._serializer = request_serializer or _json_serializer
        self._deserializer = response_deserializer or _json_deserializer

    async def call(
        self,
        service: str,
        method: str,
        request_json: str,
        target: str | None = None,
    ) -> str:
        import json

        target = target or self._default_target
        method_path = f"/{service.lstrip('/')}/{method}"

        async with grpc.aio.insecure_channel(target) as channel:
            unary = channel.unary_unary(
                method_path,
                request_serializer=self._serializer,
                response_deserializer=self._deserializer,
            )
            logger.debug("gRPC call %s @ %s", method_path, target)
            payload = json.loads(request_json)
            response = await unary(payload)
            if isinstance(response, bytes):
                response = response.decode("utf-8")
            return str(response)
