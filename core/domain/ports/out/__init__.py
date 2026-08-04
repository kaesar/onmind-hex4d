"""Output (driven) ports — abstractions the hexagon uses to reach the outside.

They live in the domain layer and reference only domain models, so the domain
never depends on any framework or adapter implementation.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from core.domain.models.abc import AbcRequest, AbcResponse
from core.domain.models.role import Role
from core.domain.models.script import ScriptResult
from core.domain.models.store import StoreItem


class RoleRepositoryPort(ABC):
    """Persistence for roles."""

    @abstractmethod
    async def save(self, role: Role) -> Role: ...

    @abstractmethod
    async def find_by_id(self, role_id: int) -> Role | None: ...

    @abstractmethod
    async def find_by_name(self, name: str) -> Role | None: ...

    @abstractmethod
    async def find_all(self) -> list[Role]: ...

    @abstractmethod
    async def find_by_name_containing(self, pattern: str) -> list[Role]: ...

    @abstractmethod
    async def exists_by_name(self, name: str) -> bool: ...

    @abstractmethod
    async def delete_by_id(self, role_id: int) -> bool: ...

    @abstractmethod
    async def count(self) -> int: ...


class NotificationPort(ABC):
    """Out-of-band notifications for role lifecycle events."""

    @abstractmethod
    async def notify_role_created(self, role: Role) -> None: ...

    @abstractmethod
    async def notify_role_updated(self, role: Role) -> None: ...

    @abstractmethod
    async def notify_role_deleted(self, role_id: int) -> None: ...


class EventPublisherPort(ABC):
    """Publishes events/messages to a bus (Kafka, SQS, SNS, EventBridge, RabbitMQ)."""

    @abstractmethod
    async def publish(self, topic: str, key: str | None, payload: str) -> None: ...


class CachePort(ABC):
    """Async key/value cache."""

    @abstractmethod
    async def get(self, key: str) -> str | None: ...

    @abstractmethod
    async def set(self, key: str, value: str, ttl_seconds: int) -> None: ...

    @abstractmethod
    async def evict(self, key: str) -> None: ...


class EmailPort(ABC):
    """Sends email through any channel (SMTP, SES...)."""

    @abstractmethod
    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_: str | None = None,
        cc: list[str] | None = None,
    ) -> None: ...


class LambdaPort(ABC):
    """Invokes serverless functions."""

    @abstractmethod
    async def invoke(self, function_name: str, payload: str) -> str: ...

    @abstractmethod
    async def invoke_async(self, function_name: str, payload: str) -> None: ...


class StorePort(ABC):
    """Object storage listing."""

    @abstractmethod
    async def list_items(self, bucket: str) -> list[StoreItem]: ...


class ScriptingPort(ABC):
    """Executes script source in a sandbox."""

    @abstractmethod
    async def execute_script(self, script: str) -> ScriptResult: ...


class ScriptSourcePort(ABC):
    """Loads script source for an allowed script file name."""

    @abstractmethod
    async def load_script(self, file_name: str) -> str: ...


class HttpPort(ABC):
    """Generic async HTTP client (equivalent of WebClient)."""

    @abstractmethod
    async def get(self, path: str, params: dict | None = None, headers: dict | None = None) -> HttpResult: ...

    @abstractmethod
    async def post(self, path: str, payload: dict | None = None, headers: dict | None = None) -> HttpResult: ...

    @abstractmethod
    async def put(self, path: str, payload: dict | None = None, headers: dict | None = None) -> HttpResult: ...

    @abstractmethod
    async def delete(self, path: str, headers: dict | None = None) -> HttpResult: ...


class GrpcClientPort(ABC):
    """Async gRPC client for generic service calls."""

    @abstractmethod
    async def call(
        self, service: str, method: str, request_json: str, target: str | None = None
    ) -> str: ...


class AbcPort(ABC):
    """Access to the XDB ABC API (sheet listing and generic operations)."""

    @abstractmethod
    async def sheet(
        self, show: str | None = None, from_: str | None = None, some: str | None = None
    ) -> AbcResponse: ...

    @abstractmethod
    async def exec(self, request: AbcRequest) -> AbcResponse: ...


@dataclass(frozen=True)
class HttpResult:
    """Outcome of an HTTP call."""

    status_code: int
    body: str


__all__ = [
    "RoleRepositoryPort",
    "NotificationPort",
    "EventPublisherPort",
    "CachePort",
    "EmailPort",
    "LambdaPort",
    "StorePort",
    "ScriptingPort",
    "ScriptSourcePort",
    "HttpPort",
    "GrpcClientPort",
    "AbcPort",
    "HttpResult",
]
