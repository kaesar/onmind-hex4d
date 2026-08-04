"""Django discovers models from ``core.models``.

Persistence entities live in the infrastructure layer
(``core/infrastructure/persistence/entities``); this module simply re-exports
them so Django's app loading registers them under the ``core`` app.
"""
from core.infrastructure.persistence.entities.role_entity import RoleEntity

__all__ = ["RoleEntity"]
