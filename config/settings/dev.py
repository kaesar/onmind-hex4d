"""Development settings: full base config with dev conveniences."""
from .base import *  # noqa: F403
from .base import HEX4D

DEBUG = True

HEX4D["profiles"] = ["dev"]

# CORS for local frontends
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_ALLOW_CREDENTIALS = True
