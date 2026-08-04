"""Settings with the RabbitMQ adapter profile activated."""
from .base import *  # noqa: F403
from .base import HEX4D

HEX4D["profiles"] = ["rabbitmq"]
