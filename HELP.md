# hex4d - Plantilla de Arquitectura Hexagonal (Python/Django-Bolt)

Una implementación completa de arquitectura hexagonal (patrón Ports & Adapters)
usando **Django-Bolt** (framework de API async sobre Django con núcleo Rust,
Actix Web + PyO3 + msgspec). Es el equivalente Python/Django de las plantillas
`hex4w` (Spring WebFlux) y `hex` (Kotlin/Micronaut).

## Características

- **Programación Asíncrona**: Handlers `async def` sobre Django-Bolt (Actix Web +
  Tokio + PyO3) y adaptadores no bloqueantes (`aioboto3`, `aiokafka`, `aio-pika`,
  `redis.asyncio`, `aiosmtplib`, `httpx`, `grpcio.aio`)
- **Arquitectura Hexagonal**: Separación clara de responsabilidades con capas de
  dominio, aplicación e infraestructura; el `core` nunca importa Django/django-bolt
- **ORM Asíncrono de Django**: Acceso a base de datos con `aget`, `acreate`,
  `afilter`, `acount`... (SQLite por defecto)
- **Enrutamiento Decorator**: Rutas HTTP mediante `BoltAPI` (equivalente a
  `RouterFunction`)
- **Testing Integral**: Tests unitarios con fakes + tests de integración con el
  `TestClient` de django-bolt
- **DTOs msgspec**: Serialización y validación de request/response con `msgspec.Struct`
- **Manejo de Errores Centralizado**: Traducción de excepciones de dominio a HTTP
  con `DomainErrorTranslator`
- **Logging Transversal**: Configuración de logging en `core/transverse`
- **Scripts QuickJS (FFI)**: Ejecución de scripts JavaScript en sandbox vía el
  wheel `quickjs` (motor QuickJS enlazado por C FFI)
- **gRPC Client**: Adaptador cliente gRPC asíncrono genérico (`grpcio.aio`)
- **Mensajería**: Adaptadores productores + consumidores para Kafka, SQS, SNS,
  EventBridge y RabbitMQ (activables por perfil de settings)

## Requisitos Previos

- **Python 3.12** (el wheel precompilado de `quickjs` solo llega hasta cp312;
  django-bolt requiere `>=3.12`)
- **uv** (gestor de entornos) o pip/pyvenv equivalente
- **Git** para clonar el repositorio

## Arquitectura Hexagonal

### Estructura de Paquetes

```
    ________________
  ./
  |
  |-- config/                    # Paquete de settings de Django (proyecto)
  |   `-- settings/              # base.py + perfiles (dev, kafka, sqs, rabbitmq)
  |-- core/                      # App Django = módulo hexagonal
  |   |-- domain/                # Capa de Dominio (Core Business Logic)
  |   |   |-- models/            # Modelos de dominio puros (Role, ScriptResult, StoreItem, ScriptWhitelist)
  |   |   |-- services/          # Servicios de dominio (RoleService)
  |   |   |-- exceptions/        # Excepciones de dominio
  |   |   `-- ports/
  |   |       `-- out/           # Puertos de salida (Repositorio, Eventos, Cache, Email, Lambda, S3, Scripts, HTTP, gRPC)
  |   |-- application/           # Capa de Aplicación (Use Cases)
  |   |   |-- dto/               # DTOs msgspec (entrada/salida)
  |   |   |-- mappers/           # Mappers entre DTOs y modelos de dominio
  |   |   |-- ports/             # Puertos de entrada (Use Cases, Protocol)
  |   |   `-- usecases/          # Implementaciones de casos de uso
  |   |-- infrastructure/        # Capa de Infraestructura (Adapters)
  |   |   |-- api/routes.py      # Adaptador HTTP entrante (BoltAPI)
  |   |   |-- configuration/     # Composition root (container.py)
  |   |   |-- persistence/       # Persistencia con el ORM asíncrono de Django
  |   |   |   |-- adapters/      # Adaptadores de repositorio
  |   |   |   |-- entities/      # Entidades ORM (RoleEntity)
  |   |   |   `-- mappers/       # Mappers de entidades
  |   |   |-- storage/           # Adaptador S3 (S3StoreAdapter)
  |   |   |-- events/            # Eventos (Kafka, SQS, SNS, EventBridge, RabbitMQ)
  |   |   |-- cache/             # Adaptador de cache (Redis)
  |   |   |-- lambda_/           # Invocación de AWS Lambda
  |   |   |-- http/              # Cliente HTTP async (httpx, equivalente a WebClient)
  |   |   |-- grpc/              # Cliente gRPC async (grpcio.aio)
  |   |   |-- notification/      # Email (SMTP) + NotificationPort
  |   |   `-- scripts/           # Scripts QuickJS (sandbox) + fuente de scripts
  |   |-- management/commands/   # consumidores (consume_kafka, consume_sqs, consume_rabbitmq)
  |   `-- transverse/            # Componentes Transversales
  |       |-- errors.py          # Traducción de errores de dominio a HTTP
  |       `-- logging_setup.py   # Configuración de logging
  `-- tests/                     # pytest (dominio, aplicación, infraestructura)
```

### Diagrama de Arquitectura

```mermaid
graph TB
    subgraph "Infrastructure Layer (Async)"
        ROUTES[BoltAPI Routes<br/>Adaptador HTTP entrante]
        ORM[Django Async ORM<br/>RoleEntity]
        CONTAINER[Composition Root<br/>container.py]
        ADAPTERS[Adaptadores<br/>S3, Redis, Email, Lambda,<br/>httpx, gRPC, Eventos]
    end

    subgraph "Application Layer"
        UC[Use Cases<br/>RoleUseCase, ScriptingUseCase...]
        PIN[Puertos de Entrada<br/>Protocol]
        POUT[Puertos de Salida<br/>Ports out]
        DTO[DTOs<br/>msgspec.Struct]
        MAP[Mappers<br/>domain <-> DTO]
    end

    subgraph "Domain Layer (Core Business Logic)"
        MODEL[Modelo de Dominio<br/>Role]
        SERVICE[RoleService<br/>Lógica de dominio]
        EXCEPTIONS[Excepciones de Dominio<br/>Business Rules]
    end

    ROUTES --> PIN
    PIN --> UC
    UC --> SERVICE
    UC --> POUT
    POUT --> ORM
    SERVICE --> MODEL
    SERVICE --> EXCEPTIONS
    UC --> MAP
    MAP --> DTO
    CONTAINER --> ROUTES
    ADAPTERS --> UC

    classDef domain fill:#e1f5fe
    classDef application fill:#f3e5f5
    classDef infrastructure fill:#e8f5e8

    class MODEL,SERVICE,EXCEPTIONS domain
    class UC,PIN,POUT,DTO,MAP application
    class ROUTES,ORM,CONTAINER,ADAPTERS infrastructure
```

## Flujo Asíncrono Completo del Ejemplo Role

### 1. Flujo de Creación de Role

```mermaid
sequenceDiagram
    participant Client
    participant BoltAPI
    participant RoleUseCase
    participant RoleService
    participant RoleRepositoryPort
    participant RoleEntity.objects
    participant Database

    Client->>BoltAPI: POST /api/v1/roles
    Note over BoltAPI: CreateRoleRequest (msgspec)

    BoltAPI->>RoleUseCase: create_role(name)
    RoleUseCase->>RoleService: create_role(name)

    RoleService->>RoleService: validateBusinessRules()
    RoleService->>RoleRepositoryPort: save(role)
    Note over RoleRepositoryPort: async

    RoleRepositoryPort->>RoleEntity.objects: acreate(name)
    RoleEntity.objects->>Database: INSERT INTO hex4d_role
    Database-->>RoleEntity.objects: RoleEntity
    RoleEntity.objects-->>RoleRepositoryPort: Role

    RoleRepositoryPort-->>RoleService: Role
    RoleService-->>RoleUseCase: Role
    RoleUseCase-->>BoltAPI: RoleResponse
    BoltAPI-->>Client: HTTP 200 + {"data": RoleResponse}
```

### 2. Características Asíncronas Clave

- **async/await**: Todos los métodos de puertos y casos de uso son `async def`
- **No bloqueante**: Los adaptadores I/O usan clientes asíncronos propios del
  stack Python (`aioboto3`, `httpx`, `redis.asyncio`, ...)
- **Concurrencia**: Django-Bolt ejecuta handlers async sobre Actix Web/Tokio
  sin bloquear; los scripts CPU-intensivos se ejecutan con `asyncio.to_thread`
- **Manejo de Errores**: Las excepciones de dominio se propagan y se traducen a
  `HTTPException` en la frontera HTTP

### 3. Manejo de Errores (DomainErrorTranslator)

Ubicado en `core/transverse/errors.py`. Cada endpoint de `core/infrastructure/api/routes.py`
envuelve la llamada al hexágono en `try/except` y traduce la excepción con
`DomainErrorTranslator.translate()`, lanzando `HTTPException` de django-bolt
como respuesta.

Mapeo de excepciones a HTTP status:

| Excepción | HTTP Status | code |
|---|---|---|
| `RoleNotFound` | 404 NOT_FOUND | `ROLE_NOT_FOUND` |
| `RoleAlreadyExists` | 409 CONFLICT | `ROLE_ALREADY_EXISTS` |
| `SystemRole` | 403 FORBIDDEN | `SYSTEM_ROLE` |
| `ScriptNotAllowed` | 403 FORBIDDEN | `SCRIPT_NOT_ALLOWED` |
| `ValueError` | 400 BAD_REQUEST | `VALIDATION_ERROR` |
| Cualquier otra | 500 INTERNAL_SERVER_ERROR | `INTERNAL_ERROR` |

## Inicio Rápido

### Instalación y Ejecución

1. **Clonar el repositorio**:
```bash
git clone <repo-url> hex4d
cd hex4d
```

2. **Crear entorno con Python 3.12**:
```bash
uv python install 3.12
uv venv --python 3.12 .venv
uv pip install -p .venv -r requirements-dev.txt
```

3. **(Opcional) Configurar variables de entorno**:
```bash
cp .env.example .env
```

4. **Ejecutar las migraciones y el servidor**:
```bash
python manage.py migrate
python manage.py runbolt --dev
```

La aplicación se inicia en `http://localhost:8000` (o el puerto indicado con `--port`).

5. **Verificar que la aplicación esté funcionando**:
```bash
curl http://localhost:8000/api/v1/health
```

### Ejecutar Tests

```bash
# Ejecutar todos los tests
python -m pytest -q

# Ejecutar solo tests de un módulo
python -m pytest tests/domain

# Lint
python -m ruff check .
```

## API Endpoints

### Endpoints Disponibles

| Método | Endpoint | Descripción | Request Body | Response |
|--------|----------|-------------|--------------|----------|
| `GET`  | `/api/v1/health` | Estado de salud de la aplicación | - | `{status, service}` |
| `GET`  | `/api/v1/info` | Información de la aplicación | - | `{name, version, ...}` |
| `POST` | `/api/v1/roles` | Crear un role | `CreateRoleRequest` | `{data: RoleResponse}` |
| `GET`  | `/api/v1/roles` | Obtener todos los roles | - | `{data: [RoleResponse]}` |
| `GET`  | `/api/v1/roles/{id}` | Obtener role por ID | - | `{data: RoleResponse}` |
| `PUT`  | `/api/v1/roles/{id}` | Actualizar role por ID | `UpdateRoleRequest` | `{data: RoleResponse}` |
| `DELETE` | `/api/v1/roles/{id}` | Eliminar role por ID | - | `{data: null}` |
| `GET`  | `/api/v1/roles/search?name={pattern}` | Buscar roles por patrón de nombre | - | `{data: [RoleResponse]}` |
| `GET`  | `/api/v1/roles/count` | Contar roles | - | `{data: {count: n}}` |
| `POST` | `/api/v1/scripts/execute` | Ejecutar archivo `.js` whitelisteado (QuickJS) | `{ "script": "hello.js" }` | `{data: ScriptResultResponse}` |
| `GET`  | `/api/v1/store/items?bucket={name}` | Listar objetos de un bucket S3 | - | `{data: [StoreItemResponse]}` |
| `POST` | `/api/v1/notifications/email` | Enviar email | `SendEmailRequest` | `{data: {sent: true}}` |

### Ejemplos de Uso

#### Crear un Role
```bash
curl -X POST http://localhost:8000/api/v1/roles \
  -H "Content-Type: application/json" \
  -d '{"name": "ADMIN"}'
```

**Respuesta**:
```json
{
  "data": {
    "id": 2,
    "name": "ADMIN",
    "created_at": "2026-08-04T11:29:12.482360",
    "is_system_role": true
  }
}
```

#### Obtener todos los Roles
```bash
curl http://localhost:8000/api/v1/roles
```

**Respuesta**:
```json
{
  "data": [
    { "id": 2, "name": "ADMIN", "created_at": "2026-08-04T11:29:12", "is_system_role": true },
    { "id": 1, "name": "SENIOR", "created_at": "2026-08-04T11:29:32", "is_system_role": false }
  ]
}
```

#### Obtener / Actualizar / Eliminar Role por ID
```bash
curl http://localhost:8000/api/v1/roles/1

curl -X PUT http://localhost:8000/api/v1/roles/1 \
  -H "Content-Type: application/json" -d '{"name":"SENIOR"}'

curl -X DELETE http://localhost:8000/api/v1/roles/1
```

#### Buscar Roles por Nombre
```bash
curl "http://localhost:8000/api/v1/roles/search?name=SEN"
```

#### Ejecutar Script JavaScript (archivo whitelisteado)

Ruta: `POST /api/v1/scripts/execute`
Body: `{ "script": "<nombre-archivo.js>" }` → `{ script, output, error }`

Solo se ejecutan archivos listados en `HEX4D["scripts"]["allowed"]` (settings) y
presentes en `core/infrastructure/scripts/` (config: `scripts.location`).

| Archivo |
|---------|
| `hello.js` |
| `example.js` |

```python
# config/settings/base.py
HEX4D = {
    "scripts": {
        "location": "core/infrastructure/scripts",
        "allowed": ["hello.js", "example.js"],
    }
}
```

Para registrar un nuevo script: agregar el nombre a la lista `allowed` (sin
recompilar) y colocar el archivo en `scripts.location`. Nombre no permitido →
`403 SCRIPT_NOT_ALLOWED`.

**Respuesta** (ejemplo):
```json
{
  "data": { "script": null, "output": "{\"count\":5,\"sum\":15}", "error": null }
}
```

Flujo: nombre → `ScriptWhitelist` → carga desde `FileScriptSourceAdapter`
(protege contra path traversal) → `QuickJsScriptingAdapter` (sandbox).

#### Listar Objetos de un Bucket S3
```bash
curl "http://localhost:8000/api/v1/store/items?bucket=my-bucket"
```

**Respuesta**:
```json
{
  "data": [
    { "key": "documents/report.pdf", "size": 102400, "last_modified": "2026-08-04T10:30:00", "etag": "\"d41d8cd98f00b204e9800998ecf8427e\"" }
  ]
}
```

#### XDB - Sheet y GraphQL (AbcWebClient + AbcSheetUseCase)

hex4d expone un endpoint GraphQL que actúa como **Backend For Frontend** sobre la API
`/abc` de XDB (equivalente a `AbcGraphqlResolver` de hex4w). El resolver
(`core/infrastructure/graphql/schema.py`) consume `AbcSheetUseCase` → `AbcPort`
(`AbcWebClientAdapter` sobre `HttpPort`/httpx) → `POST /abc`.

Flujo hexagonal: `POST /graphql` → `AbcSheetUseCase.sheet/sheets` → `AbcWebClientAdapter`
→ `POST {XDB_BASE_URL}/abc`.

**Configuración** (`config/settings/base.py`):
```python
HEX4D = {
    "xdb": {
        "base_url": "http://localhost:8082",
        "default_from": "xykit",
        "default_some": "sheet",
        "default_show": "kit01 sheetid, kit02 name, kit03 title, kit05 model",
    },
    "graphql": {
        "enabled": True,   # GRAPHQL_ENABLED
        "endpoint": "/graphql",
    },
}
```

Habilitado por defecto; el endpoint está en `/graphql`. En modo dev, el explorador
GraphiQL está en `/graphiql`.

**Operaciones del cliente `AbcWebClient`** (`AbcPort`):

| Método | `what` | Descripción |
|--------|--------|-------------|
| `sheet(show, from_, some)` | `find` | Listar hoja/colección |
| `find(request)` | `find` | Buscar registros |
| `insert(request)` | `insert` | Insertar registro |
| `update(request)` | `update` | Actualizar registro |
| `remove(request)` | `delete` | Eliminar registro |
| `create(request)` | `create` | Crear colección |
| `drop(request)` | `drop` | Borrar colección |
| `define(request)` | `define` | Definir esquema (`puts`: `col=alias,...`) |
| `whoami()` | `call=whoami` | Identidad usuario |
| `signup(data)` | `call=signup` | Registro usuario |
| `exec(request)` / `ask` | genérico | Rutea por `what` |

**Respuesta estándar** (`AbcResponse`):
```json
{
  "ok": true,
  "status": 200,
  "message": "OK",
  "total": 10,
  "data": []
}
```

#### Queries GraphQL disponibles

```graphql
# 1. Consulta un sheet individual (equivalente a AbcWebClient.sheet)
query {
  abcSheet(show: "orders", from: "customers", some: "sheet") {
    ok status message total data
  }
}

# 2. Consulta múltiples sheets en un solo request (se disparan en paralelo)
query {
  abcSheets(requests: [
    { show: "orders", from: "customers", some: "sheet" }
    { show: "products", from: "inventory", some: "sku,qty" }
  ]) {
    ok status message total data
  }
}
```

```bash
curl -X POST http://localhost:8000/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"{ abcSheet(show: \"kit01,kit02\", from: \"xykit\", some: \"sheet\") { ok status total data } }"}'
```

El query `abcSheets` dispara múltiples llamadas `sheet()` en paralelo
(`asyncio.gather`) y retorna todas las respuestas combinadas.

## Configuración

### Dependencias Principales

El proyecto usa las siguientes dependencias clave (`requirements.txt`):

```
Django>=5.0,<5.2
django-bolt>=0.9,<0.10
django-storages>=1.14,<1.15      # S3 storage opcional (FileField)
python-decouple>=3.8,<3.9        # configuración por variables de entorno
aioboto3>=13.0,<16               # AWS async (S3, SQS, SNS, EventBridge, Lambda)
aiokafka>=0.11,<0.13            # Kafka async
aio-pika>=9.4,<10               # RabbitMQ async
redis>=5.0,<6                   # Redis async
aiosmtplib>=3.0,<4             # Email SMTP async
grpcio>=1.64,<2                # gRPC async
protobuf>=4.25,<6
quickjs>=1.19,<2               # Motor JavaScript (QuickJS, vía C FFI)
graphql-core>=3.2,<4           # GraphQL (BFF sobre XDB ABC)
```

### Configuración de Perfiles de Settings

Equivalente a los Spring profiles: cada perfil es un módulo de settings que
establece `HEX4D["profiles"]`. Los adaptadores de eventos se eligen según el
perfil activo en el composition root.

```python
# config/settings/dev.py
from .base import *
from .base import HEX4D
HEX4D["profiles"] = ["dev"]
```

Para lanzar con un perfil de mensajería, se elige el módulo de settings:

```bash
DJANGO_SETTINGS_MODULE=config.settings.kafka     python manage.py runbolt --dev
DJANGO_SETTINGS_MODULE=config.settings.sqs       python manage.py runbolt --dev
DJANGO_SETTINGS_MODULE=config.settings.rabbitmq  python manage.py runbolt --dev
```

### Composition Root (DI manual sin framework)

Python no incluye un contenedor DI maduro, por lo que el cableado se hace en
`core/infrastructure/configuration/container.py` (equivalente a
`ApplicationConfiguration` en hex4w). El `Container` establece el puerto de
eventos según el perfil activo y construye los casos de uso con sus dependencias:

```python
def event_publisher_port(self) -> EventPublisherPort:
    if "kafka" in self._profiles:
        return KafkaEventPublisherAdapter(...)
    if "rabbitmq" in self._profiles:
        return RabbitMQEventPublisherAdapter(...)
    if "sqs" in self._profiles:
        return SqsEventSenderAdapter(...)
    ...
    return LoggingEventPublisherAdapter()
```

### Configuración de Base de Datos (SQLite)

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / config("SQLITE_NAME", default="db.sqlite3"),
    }
}
```

### Configuración S3 (MinIO / RustFS)

```python
HEX4D = {
    "s3": {
        "access_key_id": config("S3_ACCESS_KEY_ID", default=""),
        "secret_access_key": config("S3_SECRET_ACCESS_KEY", default=""),
        "bucket": config("S3_STORAGE_BUCKET_NAME", default="hex4d-bucket"),
        "endpoint_url": config("S3_ENDPOINT_URL", default="http://localhost:9000") or None,
        "region": config("S3_REGION_NAME", default="us-east-1"),
        "force_path_style": True,
    }
}
```

### Kafka (opcional, perfil `kafka`)

Habilita un consumidor que ejecuta scripts vía mensajes Kafka (comando
`consume_kafka`). Requiere un descriptor de settings `config/settings/kafka.py`.

#### Activación

```bash
DJANGO_SETTINGS_MODULE=config.settings.kafka python manage.py consume_kafka
```

#### Configuración (`settings`)

```python
HEX4D = {
    "kafka": {
        "bootstrap_servers": config("KAFKA_BOOTSTRAP_SERVERS", default="localhost:9092"),
        "commands_topic": config("KAFKA_COMMANDS_TOPIC", default="hex4d.commands"),
        "results_topic": config("KAFKA_RESULTS_TOPIC", default="hex4d.results"),
        "group_id": config("KAFKA_GROUP_ID", default="hex4d-consumers"),
    }
}
```

#### Mensaje de comando (entrada, topic `hex4d.commands`)

```json
{
  "script": "hello.js",
  "correlationId": "req-123"
}
```

El consumidor (`KafkaEventConsumerAdapter`) deserializa `ScriptCommand`, ejecuta
el script vía `ScriptingUseCase` y publica el resultado.

#### Mensaje de resultado (salida, topic `hex4d.results`)

Éxito:
```json
{
  "correlationId": "req-123",
  "output": "Hello from hex4d scripts!",
  "error": null
}
```

Error:
```json
{
  "correlationId": "req-123",
  "output": null,
  "error": "Script 'noexiste.js' is not allowed"
}
```

#### Notas
- Kafka deshabilitado por defecto (no requiere broker).
- El procesamiento compartido vive en `core/infrastructure/events/base.py`
  (`ScriptCommandProcessor`), usado por Kafka, SQS y RabbitMQ.

### AWS SQS (opcional, perfil `sqs`)

Adaptadores por `aioboto3` para colas SQS.

#### Activación

```bash
DJANGO_SETTINGS_MODULE=config.settings.sqs python manage.py consume_sqs
```

#### Configuración

```python
HEX4D = {
    "sqs": {
        "queue_url": config("SQS_QUEUE_URL", default=""),
        "results_queue_url": config("SQS_RESULTS_QUEUE_URL", default=""),
    }
}
```

- `SqsEventSenderAdapter` — publica eventos a SQS implementando `EventPublisherPort`.
  El `topic` se mapea a `queueUrl`; el `key` como atributo de mensaje.
- `SqsEventConsumerAdapter` — consume mensajes SQS: long-poll → deserializa
  `ScriptCommand` → ejecuta script vía `ScriptingUseCase` → publica resultado vía
  `EventPublisherPort` → borra el mensaje de la cola (delete-on-success). Si el
  procesamiento falla, no borra (permite reprocessing/poison re-drive).

### RabbitMQ (opcional, perfil `rabbitmq`)

Empaquetar con `aio-pika`. El patrón es idéntico al de Kafka.

#### Activación

```bash
DJANGO_SETTINGS_MODULE=config.settings.rabbitmq python manage.py consume_rabbitmq
```

#### Configuración

```python
HEX4D = {
    "rabbitmq": {
        "url": config("RABBITMQ_URL", default="amqp://guest:guest@localhost:5672/"),
        "commands_queue": config("RABBITMQ_COMMANDS_QUEUE", default="hex4d.commands"),
        "results_exchange": config("RABBITMQ_RESULTS_EXCHANGE", default="hex4d.results"),
    }
}
```

- `RabbitMQEventPublisherAdapter` — publica eventos implementando
  `EventPublisherPort`. El `topic` se mapea a `exchange`; el `key` a `routingKey`.
- `RabbitMQEventConsumerAdapter` — consume mensajes de la cola de comandos,
  deserializa `ScriptCommand`, ejecuta el script vía `ScriptingUseCase` y
  publica el resultado.

### AWS SNS (opcional, perfil `sns`)

Adaptador para topics SNS usando `aioboto3`.

#### Activación

```bash
# config/settings/sns.py -> HEX4D["profiles"] = ["sns"]
DJANGO_SETTINGS_MODULE=config.settings.sns python manage.py runbolt --dev
```

#### Configuración

```python
HEX4D["sns"] = {"topic_arn": config("SNS_TOPIC_ARN", default="arn:aws:sns:...:hex4d")}
```

- `SnsEventSenderAdapter` — publica eventos a SNS implementando
  `EventPublisherPort`. El `topic` se mapea a `topicArn`.

### AWS EventBridge (opcional, perfil `eventbridge`)

Adaptador para buses de eventos usando `aioboto3` (`put_events`).

#### Activación

```bash
# config/settings/eventbridge.py -> HEX4D["profiles"] = ["eventbridge"]
DJANGO_SETTINGS_MODULE=config.settings.eventbridge python manage.py runbolt --dev
```

#### Configuración

```python
HEX4D["eventbridge"] = {"bus": config("EVENTBRIDGE_BUS", default="default")}
```

- `EventBridgeEventSenderAdapter` — publica eventos vía `PutEventsRequest`. El
  `topic` se mapea a `eventBusName`. Campos: `DetailType`="ScriptExecution",
  `Source`="hex4d.application", `Detail`=payload.

### gRPC (opcional)

Adaptador cliente gRPC asíncrono genérico (`core/infrastructure/grpc/grpc_client_adapter.py`)
construido con `grpcio.aio`.

#### Configuración

```python
HEX4D = {
    "grpc": {"target": config("GRPC_TARGET", default="localhost:50051")}
}
```

#### Cómo funciona

1. `GrpcClientAdapter` implementa `GrpcClientPort`.
2. `call(service, method, request_json, target)` abre un
   `grpc.aio.insecure_channel(target)` y dispara una llamada unaria con
   `channel.unary_unary("/service/method", ...)`.
3. Por defecto usa serializadores JSON para prototipado rápido; en producción se
   inyectan los codecs generados por protobuf del contrato real.

> Nota: es un scaffold genérico — para un contrato concreto se reemplazan
> `request_serializer` / `response_deserializer` con los de protobuf generado.

### Redis Cache (opcional)

Adaptador de cache asíncrono con `redis.asyncio`. `CachePort` es un puerto de
salida genérico reutilizable por cualquier caso de uso.

#### Configuración

```python
HEX4D = {
    "cache": {"redis_url": config("REDIS_URL", default="redis://localhost:6379/0")}
}
```

#### Componentes

| Clase | Paquete | Rol |
|---|---|---|
| `CachePort` | `core/domain/ports/out/` | Puerto de salida genérico (get/set/evict) |
| `RedisCacheAdapter` | `core/infrastructure/cache/` | Adaptador concreto usando `redis.asyncio` |

#### Reutilizar el cache desde otro caso de uso

`CachePort` es genérico: cualquier caso de uso puede inyectarlo directamente
sin crear un adaptador Redis nuevo.

```python
async def get_data(self, id: str):
    cached = await self.cache.get(f"prefix:{id}")
    if cached is not None:
        return cached
    data = await self.fetch_from_db(id)
    await self.cache.set(f"prefix:{id}", to_json(data), ttl_seconds=60)
    return data
```

## Scripts con QuickJS (FFI)

### Seguridad

El motor `quickjs` crea un `Context` aislado por ejecución, sin objetos del host.
Cada ejecución corre dentro de `asyncio.to_thread` (bloqueo contenido):

| Medida | Valor |
|---|---|
| Contexto | Nuevo por ejecución (aislado) |
| Objetos del host | Ninguno expuesto |
| Concurrencia | `asyncio.to_thread` (fuera del event loop) |
| Path traversal | Bloqueado en `FileScriptSourceAdapter` |

Los scripts **solo** pueden usar sintaxis estándar de JavaScript; no tienen
acceso a archivos, sockets ni objetos del host.

### Uso

```bash
curl -X POST http://localhost:8000/api/v1/scripts/execute \
  -H "Content-Type: application/json" \
  -d '{"script":"hello.js"}'
```

## AWS Lambda (opcional)

Adaptador para invocación directa de funciones Lambda (sin API Gateway) usando
`aioboto3`. Implementa `LambdaPort`.

### Configuración

```python
HEX4D = {
    "lambda": {
        "region": config("LAMBDA_REGION", default="us-east-1"),
        "endpoint": config("LAMBDA_ENDPOINT", default="") or None,  # LocalStack opcional
    }
}
```

### Uso

```python
result = await lambda_port.invoke("my-function", '{"input":"x"}')
await lambda_port.invoke_async("my-function", '{"input":"x"}')
```

`LambdaPort`:

| Método | InvocationType | Comportamiento |
|---|---|---|
| `invoke(fn, payload)` | `REQUEST_RESPONSE` (default) | Espera a que Lambda termine y devuelve el payload |
| `invoke_async(fn, payload)` | `EVENT` | AWS encola el evento y devuelve inmediatamente |

## Notificaciones (Email)

### Arquitectura

`EmailPort` (puerto de salida) + `SmtpEmailAdapter` (adaptador concreto) en
`core/infrastructure/notification/`. El envío usa `aiosmtplib` (SMTP async,
compatible con Mailpit).

Por defecto, el puerto de notificación de eventos de role usa
`LoggingNotificationAdapter` (solo registra); se puede intercambiar por una
implementación basada en `EventPublisherPort` en el composition root.

### Configuración

```python
HEX4D = {
    "email": {
        "host": config("SMTP_HOST", default="localhost"),
        "port": config("SMTP_PORT", default=1025, cast=int),
        "username": config("SMTP_USERNAME", default=""),
        "password": config("SMTP_PASSWORD", default=""),
        "use_tls": config("SMTP_USE_TLS", default=False, cast=bool),
        "from": config("EMAIL_FROM", default="hex4d@localhost"),
        "endpoint_enabled": config("EMAIL_ENDPOINT_ENABLED", default=True, cast=bool),
    }
}
```

### Endpoint de Envío de Email

**Endpoint:**
```
POST /api/v1/notifications/email
Content-Type: application/json
```

**Body:**
```json
{
  "to": "user@example.com",
  "subject": "Hello",
  "from": "noreply@hex4d.local",
  "cc": ["admin@example.com"],
  "body": "Mensaje de prueba"
}
```

`from` y `cc` son opcionales. Si `from` no se envía, se usa `HEX4D["email"]["from"]`.

**Respuesta exitosa (200):**
```json
{"data": {"sent": true}}
```

### Testing con Mailpit

```bash
# Iniciar Mailpit
docker run -d -p 1025:1025 -p 8025:8025 mailpit/mailpit

# Ver emails enviados
curl http://localhost:8025/api/v1/messages
```

## Testing

### Estrategia de Testing

Pirámide de testing equivalente a hex4w:

1. **Tests Unitarios (dominio + aplicación)**
   - Modelos y reglas de dominio (`tests/domain/`)
   - Servicios de dominio con fakes (`tests/fakes.py`)
   - Casos de uso y mappers (`tests/application/`)

2. **Tests de Integración (infraestructura)**
   - Adaptador de repositorio con la base de datos de prueba (`pytest-django`)
   - `HttpWebClientAdapter` con `httpx.MockTransport`
   - `QuickJsScriptingAdapter`, `ScriptCommandProcessor`

3. **Tests End-to-End (API)**
   - `TestClient` de django-bolt sobre las rutas del `BoltAPI` (`tests/infrastructure/test_api_routes.py`)

### Ejemplo de Test de Dominio (con fake del puerto)

```python
class TestRoleService:
    @pytest.fixture
    def unit(self):
        repository = FakeRoleRepository()
        notification = FakeNotification()
        return RoleService(repository, notification), repository, notification

    async def test_create_role(self, unit):
        service, _, notification = unit
        role = await service.create_role("developer")
        assert role.name == "DEVELOPER"
        assert "created:1:DEVELOPER" in notification.events
```

### Ejemplo de Test de API (TestClient de django-bolt)

```python
@pytest.mark.django_db
def test_crud_flow(client):
    created = client.post("/api/v1/roles", json={"name": "DEVELOPER"})
    assert created.status_code == 200
    role_id = created.json()["data"]["id"]

    assert client.delete(f"/api/v1/roles/{role_id}").status_code == 200
    assert client.get("/api/v1/roles/count").json()["data"]["count"] == 0
```

## Desarrollo y Extensión

### Diferencias Clave con hex4w (Spring WebFlux)

| Aspecto | hex4w (Spring WebFlux) | hex4d (Django-Bolt) |
|---------|------------------------|----------------------|
| **Framework** | Spring Boot WebFlux | Django + django-bolt |
| **Modelo de Programación** | Reactivo (`Mono`/`Flux`) | Asíncrono (`async def`/`await`) |
| **Controladores** | `RouterFunction` + `Handler` | Decorators de `BoltAPI` |
| **Persistencia** | R2DBC | Django Async ORM |
| **Tipos de Retorno** | `Mono<T>` / `Flux<T>` | Corrutinas / `list[T]` |
| **Testing** | StepVerifier + WebTestClient | pytest (+ fakes) + TestClient |
| **Base de Datos** | H2 con R2DBC | SQLite con ORM async |
| **DI** | Contenedor Spring (beans) | Composition root manual (`container.py`) |
| **Scripts** | GraalJS (GraalVM) | QuickJS (wheel, C FFI) |

### Cómo Extender la Plantilla con Nuevas Entidades

#### 1. Crear el Modelo de Dominio

```python
# core/domain/models/user.py
@dataclass(frozen=True)
class User:
    username: str
    email: str
    id: int | None = None
    created_at: datetime = field(default_factory=_utcnow_naive)

    def __post_init__(self):
        if not self.username:
            raise ValueError("Username cannot be blank")
```

#### 2. Crear el Servicio de Dominio

```python
# core/domain/services/user_service.py
class UserService:
    def __init__(self, repository: UserRepositoryPort, notification: NotificationPort | None = None):
        self._repository = repository
        self._notification = notification

    async def create_user(self, username: str, email: str) -> User:
        self._validate(username, email)
        return await self._repository.save(User.create(username, email))
```

#### 3. Definir DTOs

```python
# core/application/dto/user.py
class CreateUserRequest(msgspec.Struct, kw_only=True):
    username: str
    email: str

class UserResponse(msgspec.Struct, kw_only=True, frozen=True):
    id: int
    username: str
    email: str
    created_at: datetime
```

#### 4. Crear Puertos

```python
# core/application/ports/__init__.py
class CreateUserPort(Protocol):
    async def create_user(self, name: str) -> UserResponse: ...

# core/domain/ports/out/__init__.py
class UserRepositoryPort(ABC):
    @abstractmethod
    async def save(self, user: User) -> User: ...

    @abstractmethod
    async def find_by_id(self, user_id: int) -> User | None: ...
```

#### 5. Caso de Uso

```python
# core/application/usecases/user_use_case.py
class UserUseCase:
    def __init__(self, service: UserService, mapper: UserMapper):
        self._service = service
        self._mapper = mapper

    async def create_user(self, username: str, email: str) -> UserResponse:
        return self._mapper.to_response(await self._service.create_user(username, email))
```

#### 6. Crear Entidad ORM y Adaptador de Persistencia

```python
# core/infrastructure/persistence/entities/user_entity.py
class UserEntity(models.Model):
    username = models.CharField(max_length=100, unique=True)
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "hex4d_user"
```

```python
# core/infrastructure/persistence/adapters/user_repository_adapter.py — re-export de
# la entidad en core/models.py para que Django la registre
async def save(self, user: User) -> User:
    entity = await UserEntity.objects.acreate(username=user.username, email=user.email)
    return to_domain(entity)
```

> Recuerda re-exportar las nuevas entidades en `core/models.py` para que Django
> las descubra, y ejecutar `python manage.py makemigrations`.

#### 7. Crear Handlers/Rutas en el Adaptador HTTP

```python
# core/infrastructure/api/routes.py
@api.post("/api/v1/users")
async def create_user(payload: CreateUserRequest) -> dict:
    try:
        user = await get_container().user_service_port().create_user(
            payload.username, payload.email
        )
        return {"data": user}
    except Exception as error:
        raise _handle(error) from error
```

#### 8. Registrar el Caso de Uso en el Composition Root

```python
# core/infrastructure/configuration/container.py
def user_service_port(self) -> UserUseCase:
    service = UserService(
        role_repository=UserRepositoryAdapter(),
        notification=self.notification_port(),
    )
    return UserUseCase(service, UserMapper())
```

### Mejores Prácticas para Desarrollo Asíncrono

1. **Evitar bloqueos**: No usar operaciones Síncronas bloqueantes en el event loop;
   usa `asyncio.to_thread` para CPU/I-O bloqueante (ej. QuickJS)
2. **Composición**: Usar `await` y `asyncio.gather` para componer operaciones async
3. **Manejo de Errores**: Traducir excepciones de dominio en la frontera HTTP
4. **Testing**: Usar fakes de puertos para dominio/aplicación y el `TestClient`
   de django-bolt para la API
5. **Dependency Inversion**: El dominio define los puertos; la infraestructura los implementa
6. **Settings**: Mantener la configuración de adaptadores en `HEX4D` y elegir
   perfiles por módulo de settings

## Resilience (N/A en la plantilla base)

En esta plantilla base no se incluye Circuit Breaker (no hay dependencia de
resilience4j). Si los adaptadores de infraestructura (S3, Lambda, HTTP, gRPC)
necesitan tolerancia a fallos, se recomienda añadir un helper en
`core/transverse/` que envuelva las corrutinas con reintentos/backoff (p. ej.
usando `tenacity` o `asyncio` + política de reintentos), siguiendo el mismo
patrón que `CircuitBreakerGeneric` de hex4w.

## Monitoreo y Observabilidad

### Endpoints

- `GET /api/v1/health` — Estado de salud de la aplicación
- `GET /api/v1/info` — Información de la aplicación

### Logging

La configuración de logging vive en `core/transverse/logging_setup.py`
(`configure_logging()`). Se pueden ajustar niveles por logger:

```python
# core/transverse/logging_setup.py
for noisy in ("aiobotocore", "botocore", "urllib3"):
    logging.getLogger(noisy).setLevel(logging.WARNING)
```