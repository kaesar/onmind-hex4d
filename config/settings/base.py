"""Base Django settings. Environment-driven via python-decouple.

Adapter profiles (mirroring hex4w Spring profiles) are layered on top of this
module in ``config/settings/*.py``. The ``HEX4D_*`` options below are read by the
composition root in ``core/infrastructure/configuration``.
"""
from pathlib import Path

from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config("DJANGO_SECRET_KEY", default="django-insecure-dev-key-change-in-production")
DEBUG = config("DJANGO_DEBUG", default=True, cast=bool)
ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", default="localhost,127.0.0.1").split(",")

INSTALLED_APPS = [
    "django_bolt",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "storages",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / config("SQLITE_NAME", default="db.sqlite3"),
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---- S3 / storage ----------------------------------------------------------
AWS_ACCESS_KEY_ID = config("S3_ACCESS_KEY_ID", default="")
AWS_SECRET_ACCESS_KEY = config("S3_SECRET_ACCESS_KEY", default="")
AWS_STORAGE_BUCKET_NAME = config("S3_STORAGE_BUCKET_NAME", default="hex4d-bucket")
AWS_S3_ENDPOINT_URL = config("S3_ENDPOINT_URL", default="http://localhost:9000")
AWS_S3_REGION_NAME = config("S3_REGION_NAME", default="us-east-1")
AWS_S3_USE_SSL = config("S3_USE_SSL", default=False, cast=bool)
AWS_S3_ADDRESSING_STYLE = "path"
AWS_DEFAULT_ACL = None

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# ---- App-specific configuration read by the composition root ----------------
HEX4D = {
    "s3": {
        "access_key_id": AWS_ACCESS_KEY_ID,
        "secret_access_key": AWS_SECRET_ACCESS_KEY,
        "bucket": AWS_STORAGE_BUCKET_NAME,
        "endpoint_url": AWS_S3_ENDPOINT_URL or None,
        "region": AWS_S3_REGION_NAME,
        "force_path_style": True,
    },
    "kafka": {
        "bootstrap_servers": config("KAFKA_BOOTSTRAP_SERVERS", default="localhost:9092"),
        "commands_topic": config("KAFKA_COMMANDS_TOPIC", default="hex4d.commands"),
        "results_topic": config("KAFKA_RESULTS_TOPIC", default="hex4d.results"),
        "group_id": config("KAFKA_GROUP_ID", default="hex4d-consumers"),
    },
    "rabbitmq": {
        "url": config("RABBITMQ_URL", default="amqp://guest:guest@localhost:5672/"),
        "commands_queue": config("RABBITMQ_COMMANDS_QUEUE", default="hex4d.commands"),
        "results_exchange": config("RABBITMQ_RESULTS_EXCHANGE", default="hex4d.results"),
    },
    "sqs": {
        "queue_url": config("SQS_QUEUE_URL", default=""),
        "results_queue_url": config("SQS_RESULTS_QUEUE_URL", default=""),
    },
    "cache": {
        "redis_url": config("REDIS_URL", default="redis://localhost:6379/0"),
    },
    "email": {
        "host": config("SMTP_HOST", default="localhost"),
        "port": config("SMTP_PORT", default=1025, cast=int),
        "username": config("SMTP_USERNAME", default=""),
        "password": config("SMTP_PASSWORD", default=""),
        "use_tls": config("SMTP_USE_TLS", default=False, cast=bool),
        "from": config("EMAIL_FROM", default="hex4d@localhost"),
        "endpoint_enabled": config("EMAIL_ENDPOINT_ENABLED", default=True, cast=bool),
    },
    "lambda": {
        "region": config("LAMBDA_REGION", default="us-east-1"),
        "endpoint": config("LAMBDA_ENDPOINT", default="") or None,
    },
    "grpc": {
        "target": config("GRPC_TARGET", default="localhost:50051"),
    },
    "http": {
        "base_url": config("HTTP_BASE_URL", default="https://api.example.com"),
        "connect_timeout_ms": config("HTTP_CONNECT_TIMEOUT", default=5000, cast=int),
        "read_timeout_ms": config("HTTP_READ_TIMEOUT", default=10000, cast=int),
    },
    "scripts": {
        "location": "core/infrastructure/scripts",
        "allowed": ["hello.js", "example.js"],
    },
    "xdb": {
        "base_url": config("XDB_BASE_URL", default="http://localhost:8082"),
        "default_from": config("XDB_DEFAULT_FROM", default="xykit"),
        "default_some": config("XDB_DEFAULT_SOME", default="sheet"),
        "default_show": config(
            "XDB_DEFAULT_SHOW",
            default="kit01 sheetid, kit02 name, kit03 title, kit05 model",
        ),
    },
    "graphql": {
        "enabled": config("GRAPHQL_ENABLED", default=True, cast=bool),
        "endpoint": config("GRAPHQL_ENDPOINT", default="/graphql"),
    },
}
