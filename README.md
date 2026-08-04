# hex4d — Django-Bolt app template with Hexagonal Architecture

Application template built on **Django-Bolt** (Rust-powered async API framework for Django)
using a strict **Hexagonal (Ports & Adapters)** architecture. It is the Python/Django
counterpart of the `hex4w` (Spring WebFlux) and `hex` (Micronaut) templates.

## Architecture

```
domain/          # Pure business logic: models, services, exceptions, output ports (Protocols)
application/     # Use cases, DTOs (msgspec), mappers, input ports
infrastructure/  # Adapters: BoltAPI routes, Django ORM, S3, Redis, SMTP, httpx, gRPC, scripts,
                 #   and messaging (Kafka/SQS/SNS/EventBridge/RabbitMQ) + composition root
transverse/      # Cross-cutting: logging, domain-error mapping
```

Dependency rule: `domain` depends on nothing; `application` depends on `domain`;
`infrastructure` depends on both. All adapters are chosen in the **composition root**
(`core/infrastructure/configuration/container.py`), mirroring `ApplicationConfiguration`
in hex4w.

```
config/                        # Django settings package (base.py + profiles)
core/
├── api.py                     # BoltAPI autodiscovery entry point
├── domain/
│   ├── models/                # Role, ScriptResult, StoreItem, ScriptWhitelist (pure Python)
│   ├── services/              # RoleService (business rules + notifications)
│   ├── exceptions/            # RoleNotFound, RoleAlreadyExists, SystemRole, ScriptNotAllowed
│   └── ports/out/             # Output ports: Repository, Notification, EventPublisher, Cache,
│                              #   Email, Lambda, Store, Scripting, ScriptSource, Http, Grpc
├── application/
│   ├── dto/                   # msgspec Structs (requests/responses)
│   ├── mappers/
│   ├── ports/                 # Input ports (Protocols)
│   └── usecases/              # Role, Scripting, Email, Store use cases
├── infrastructure/
│   ├── api/routes.py          # Inbound HTTP adapter (BoltAPI)
│   ├── configuration/         # Composition root (DI without framework)
│   ├── persistence/           # Django ORM entity + RoleRepositoryAdapter
│   ├── storage/               # S3StoreAdapter (aioboto3)
│   ├── cache/                 # RedisCacheAdapter (redis.asyncio)
│   ├── lambda_/               # LambdaAdapter (invoke + invoke_async)
│   ├── http/                  # HttpWebClientAdapter + AbcWebClientAdapter (httpx)
│   ├── grpc/                  # GrpcClientAdapter (grpcio.aio)
│   ├── graphql/               # GraphQL BFF schema + GraphiQL over XDB ABC
│   ├── notification/          # SmtpEmailAdapter (aiosmtplib) + LoggingNotificationAdapter
│   ├── scripts/               # QuickJsScriptingAdapter + FileScriptSourceAdapter + *.js samples
│   └── events/                # kafka/ sqs/ sns/ eventbridge/ rabbitmq/ producers + consumers
├── management/commands/       # consume_kafka, consume_sqs, consume_rabbitmq
└── transverse/                # logging_setup, errors
tests/                         # pytest: domain, application, infrastructure
```

## Adapter matrix

| Adapter | Library | Port | Enabled by |
|---|---|---|---|
| SQL (sqlite) | Django async ORM | `RoleRepositoryPort` | default |
| S3 / MinIO | `aioboto3` | `StorePort` | default (`S3_*` env) |
| Redis cache | `redis.asyncio` | `CachePort` | `REDIS_URL` |
| Email (SMTP) | `aiosmtplib` | `EmailPort` | `SMTP_*` env (Mailpit compatible) |
| WebClient | `httpx` | `HttpPort` | `HTTP_BASE_URL` |
| XDB ABC client | `httpx` | `AbcPort` | `XDB_BASE_URL` |
| GraphQL (BFF over ABC) | `graphql-core` | `AbcSheetPort` | `GRAPHQL_ENABLED` |
| gRPC client | `grpcio.aio` | `GrpcClientPort` | `GRPC_TARGET` |
| Scripts (QuickJS FFI) | `quickjs` | `ScriptingPort` / `ScriptSourcePort` | `scripts.allowed` |
| Lambda (invoke) | `aioboto3` | `LambdaPort` | `LAMBDA_*` |
| Kafka producer/consumer | `aiokafka` | `EventPublisherPort` | profile `kafka` |
| SQS producer/consumer | `aioboto3` | `EventPublisherPort` | profile `sqs` |
| SNS producer | `aioboto3` | `EventPublisherPort` | profile `sns` |
| EventBridge producer | `aioboto3` | `EventPublisherPort` | profile `eventbridge` |
| RabbitMQ producer/consumer | `aio-pika` | `EventPublisherPort` | profile `rabbitmq` |
| Notification | logging | `NotificationPort` | default (swap for email/events) |

## Quick start

Requires Python **3.12** (the `quickjs` wheel ships prebuilt binaries only up to cp312;
django-bolt needs `>=3.12`).

```bash
uv python install 3.12
uv venv --python 3.12 .venv
uv pip install -p .venv -r requirements-dev.txt

cp .env.example .env            # optional; dev defaults work out of the box
python manage.py migrate
python manage.py runbolt --dev  # http://localhost:8000 (or --port 8765)
```

### API endpoints

| Method | Endpoint | Adapter |
|---|---|---|
| `GET` | `/api/v1/health` | — |
| `GET` | `/api/v1/info` | — |
| `POST` | `/api/v1/roles` | SQL |
| `GET` | `/api/v1/roles` | SQL |
| `GET` | `/api/v1/roles/{id}` | SQL |
| `PUT` | `/api/v1/roles/{id}` | SQL |
| `DELETE` | `/api/v1/roles/{id}` | SQL |
| `GET` | `/api/v1/roles/search?name=` | SQL |
| `GET` | `/api/v1/roles/count` | SQL |
| `POST` | `/api/v1/scripts/execute` | QuickJS |
| `GET` | `/api/v1/store/items?bucket=` | S3 |
| `POST` | `/api/v1/notifications/email` | SMTP |
| `POST` | `/graphql` | GraphQL (XDB ABC) |
| `GET` | `/graphiql` | GraphQL explorer (dev) |

```bash
curl -X POST http://localhost:8000/api/v1/roles \
  -H "Content-Type: application/json" -d '{"name":"DEVELOPER"}'

curl -X POST http://localhost:8000/api/v1/scripts/execute \
  -H "Content-Type: application/json" -d '{"script":"hello.js"}'

# GraphQL over /abc (XDB)
curl -X POST http://localhost:8000/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"{ abcSheet(show: \"kit01,kit02\", from: \"xykit\", some: \"sheet\") { ok status total data } }"}'
```

## Settings profiles

Settings are layered on `config/settings/base.py`; activate an adapter profile by
choosing the settings module (mirrors Spring profiles):

```bash
DJANGO_SETTINGS_MODULE=config.settings.kafka     python manage.py runbolt
DJANGO_SETTINGS_MODULE=config.settings.sqs       python manage.py runbolt
DJANGO_SETTINGS_MODULE=config.settings.rabbitmq  python manage.py runbolt
```

## Running consumers

Consumers run as separate asyncio loops via management commands:

```bash
DJANGO_SETTINGS_MODULE=config.settings.kafka     python manage.py consume_kafka
DJANGO_SETTINGS_MODULE=config.settings.sqs       python manage.py consume_sqs
DJANGO_SETTINGS_MODULE=config.settings.rabbitmq  python manage.py consume_rabbitmq
```

Each consumes `ScriptCommand` messages, executes the script through the hexagon and
publishes a `ScriptResultEnvelope` back to the results topic/queue (correlation-id flow).

## Testing

```bash
python -m pytest -q          # 57 tests (domain, application, infrastructure)
python -m ruff check .
```

## Design principles

1. **Dependency inversion** — domain defines ports; infrastructure implements them.
2. **Separation of concerns** — HTTP, persistence, messaging and business logic are isolated.
3. **Testability** — domain/application tested with fakes (`tests/fakes.py`); adapters
   tested in isolation.
4. **Swappable adapters** — the composition root switches implementations by profile/env.
5. **Framework-agnostic core** — the hexagon never imports Django or django-bolt.

## Adding a new feature

1. Add a pure domain model + business rules in `core/domain/models` and any output port
   in `core/domain/ports/out`.
2. Add the use case in `core/application/usecases` + DTOs/mappers.
3. Implement the adapter in `core/infrastructure/*` and register it in the composition root.
4. Expose it through `core/infrastructure/api/routes.py` (BoltAPI).
