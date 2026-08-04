"""Composition root: wires adapters to use cases from Django settings.

Mirrors hex4w ``ApplicationConfiguration``: this is the only place where the
hexagon's ports get concrete implementations. Adapters are chosen per active
profile in ``settings.HEX4D["profiles"]``.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from django.conf import settings as django_settings

from core.application.mappers.mappers import RoleMapper, ScriptingMapper, StoreMapper
from core.application.usecases.abc_use_case import AbcSheetUseCase
from core.application.usecases.email_use_case import SendEmailUseCase
from core.application.usecases.role_use_case import RoleUseCase
from core.application.usecases.scripting_use_case import ScriptingUseCase
from core.application.usecases.store_use_case import StoreUseCase
from core.domain.models.script_whitelist import ScriptWhitelist
from core.domain.ports.out import (
    AbcPort,
    EmailPort,
    EventPublisherPort,
    NotificationPort,
    RoleRepositoryPort,
    ScriptingPort,
    ScriptSourcePort,
    StorePort,
)
from core.domain.services.role_service import RoleService
from core.infrastructure.cache.redis_cache_adapter import RedisCacheAdapter
from core.infrastructure.events.eventbridge.eventbridge_event_sender_adapter import (
    EventBridgeEventSenderAdapter,
)
from core.infrastructure.events.kafka.kafka_event_publisher_adapter import (
    KafkaEventPublisherAdapter,
)
from core.infrastructure.events.logging_event_publisher_adapter import (
    LoggingEventPublisherAdapter,
)
from core.infrastructure.events.rabbitmq.rabbitmq_event_publisher_adapter import (
    RabbitMQEventPublisherAdapter,
)
from core.infrastructure.events.sns.sns_event_sender_adapter import SnsEventSenderAdapter
from core.infrastructure.events.sqs.sqs_event_sender_adapter import SqsEventSenderAdapter
from core.infrastructure.http.abc_web_client_adapter import AbcDefaults, AbcWebClientAdapter
from core.infrastructure.http.http_web_client_adapter import HttpWebClientAdapter
from core.infrastructure.lambda_.lambda_adapter import LambdaAdapter
from core.infrastructure.notification.logging_notification_adapter import (
    LoggingNotificationAdapter,
)
from core.infrastructure.notification.smtp_email_adapter import SmtpEmailAdapter
from core.infrastructure.persistence.adapters.role_repository_adapter import (
    RoleRepositoryAdapter,
)
from core.infrastructure.scripts.file_script_source_adapter import FileScriptSourceAdapter
from core.infrastructure.scripts.quickjs_scripting_adapter import QuickJsScriptingAdapter
from core.infrastructure.storage.s3_store_adapter import S3StoreAdapter

logger = logging.getLogger(__name__)


class Container:
    def __init__(self, settings=None) -> None:
        self._settings = settings or django_settings
        self._config = self._settings.HEX4D
        self._profiles = set(self._config.get("profiles", []))
        self._memo: dict = {}

    def _memoize(self, key: str, factory):
        if key not in self._memo:
            self._memo[key] = factory()
        return self._memo[key]

    # ---- Ports -> adapters ------------------------------------------------

    def role_repository_port(self) -> RoleRepositoryPort:
        return RoleRepositoryAdapter()

    def notification_port(self) -> NotificationPort:
        return LoggingNotificationAdapter()

    def email_port(self) -> EmailPort:
        cfg = self._config["email"]
        return SmtpEmailAdapter(
            host=cfg["host"],
            port=cfg["port"],
            username=cfg["username"],
            password=cfg["password"],
            use_tls=cfg["use_tls"],
            default_from=cfg["from"],
        )

    def store_port(self) -> StorePort:
        cfg = self._config["s3"]
        return S3StoreAdapter(
            access_key_id=cfg["access_key_id"],
            secret_access_key=cfg["secret_access_key"],
            region=cfg["region"],
            endpoint_url=cfg["endpoint_url"],
            force_path_style=cfg["force_path_style"],
        )

    def cache_port(self) -> RedisCacheAdapter:
        return RedisCacheAdapter.from_url(self._config["cache"]["redis_url"])

    def scripting_port(self) -> ScriptingPort:
        return QuickJsScriptingAdapter()

    def script_source_port(self) -> ScriptSourcePort:
        return FileScriptSourceAdapter(self._config["scripts"]["location"])

    def http_port(self) -> HttpWebClientAdapter:
        cfg = self._config["http"]
        return HttpWebClientAdapter(
            base_url=cfg["base_url"],
            connect_timeout_ms=cfg["connect_timeout_ms"],
            read_timeout_ms=cfg["read_timeout_ms"],
        )

    def lambda_port(self) -> LambdaAdapter:
        cfg = self._config["lambda"]
        return LambdaAdapter(region=cfg["region"], endpoint_url=cfg["endpoint"])

    def script_whitelist(self) -> ScriptWhitelist:
        return ScriptWhitelist(allowed=frozenset(self._config["scripts"]["allowed"]))

    def event_publisher_port(self) -> EventPublisherPort:
        return self._memoize("event_publisher", self._build_event_publisher)

    def _build_event_publisher(self) -> EventPublisherPort:
        if "kafka" in self._profiles:
            return KafkaEventPublisherAdapter(self._config["kafka"]["bootstrap_servers"])
        if "rabbitmq" in self._profiles:
            return RabbitMQEventPublisherAdapter(
                self._config["rabbitmq"]["url"],
                self._config["rabbitmq"]["results_exchange"],
            )
        if "sqs" in self._profiles:
            return SqsEventSenderAdapter(
                region=self._config["s3"]["region"],
                queue_url=self._config["sqs"]["queue_url"],
                endpoint_url=self._config["s3"]["endpoint_url"],
            )
        if "sns" in self._profiles:
            return SnsEventSenderAdapter(
                region=self._config["s3"]["region"],
                topic_arn=self._config["sqs"]["queue_url"] or "arn:aws:sns:us-east-1:000000000000:hex4d",
                endpoint_url=self._config["s3"]["endpoint_url"],
            )
        if "eventbridge" in self._profiles:
            return EventBridgeEventSenderAdapter(
                region=self._config["s3"]["region"],
                bus_name="default",
                endpoint_url=self._config["s3"]["endpoint_url"],
            )
        return LoggingEventPublisherAdapter()

    # ---- Use cases (input ports) ------------------------------------------

    def role_service_port(self) -> RoleUseCase:
        return self._memoize("role_use_case", self._build_role_use_case)

    def _build_role_use_case(self) -> RoleUseCase:
        service = RoleService(
            role_repository=self.role_repository_port(),
            notification=self.notification_port(),
        )
        return RoleUseCase(service, RoleMapper())

    def execute_script_port(self) -> ScriptingUseCase:
        return self._memoize("scripting_use_case", self._build_scripting_use_case)

    def _build_scripting_use_case(self) -> ScriptingUseCase:
        return ScriptingUseCase(
            script_source=self.script_source_port(),
            scripting=self.scripting_port(),
            scripting_mapper=ScriptingMapper(),
            whitelist=self.script_whitelist(),
        )

    def send_email_port(self) -> SendEmailUseCase:
        return self._memoize("email_use_case", lambda: SendEmailUseCase(self.email_port()))

    def list_store_port(self) -> StoreUseCase:
        return self._memoize("store_use_case", lambda: StoreUseCase(self.store_port(), StoreMapper()))

    def abc_port(self) -> AbcPort:
        cfg = self._config["xdb"]
        return AbcWebClientAdapter(
            http=HttpWebClientAdapter(base_url=cfg["base_url"]),
            defaults=AbcDefaults(
                default_from=cfg["default_from"],
                default_some=cfg["default_some"],
                default_show=cfg["default_show"],
            ),
        )

    def abc_sheet_port(self) -> AbcSheetUseCase:
        return self._memoize("abc_use_case", lambda: AbcSheetUseCase(self.abc_port()))

    def is_graphql_enabled(self) -> bool:
        return bool(self._config["graphql"]["enabled"])


@lru_cache
def get_container() -> Container:
    return Container()


def build_consumer_processor(container: Container):
    """Builds a ScriptCommandProcessor bound to the active event publisher."""
    from core.infrastructure.events.base import ScriptCommandProcessor

    cfg = container._config
    results_topic = cfg["kafka"]["results_topic"]
    publisher = container.event_publisher_port()
    return ScriptCommandProcessor(
        execute_script=container.execute_script_port().execute_script,
        event_publisher=publisher,
        results_topic=results_topic,
    )
