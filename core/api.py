"""Django-Bolt auto-discovers a top-level BoltAPI instance in ``<app>.api``.

This module re-exports the routes registered in the infrastructure API adapter
so ``runbolt`` mounts them automatically.
"""
from core.infrastructure.api.routes import api

__all__ = ["api"]
