"""Settings with the Kafka adapter profile activated."""
from .base import *  # noqa: F403
from .base import HEX4D

HEX4D["profiles"] = ["kafka"]
