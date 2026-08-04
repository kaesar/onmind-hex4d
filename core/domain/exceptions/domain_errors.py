"""Domain exceptions that cross the hexagon boundary.

These are intentionally framework-agnostic; the HTTP adapter (BoltAPI) maps them
to status codes.
"""


class DomainError(Exception):
    """Base class for domain-layer errors."""


class RoleError(DomainError):
    """Base class for role-related errors."""


class RoleAlreadyExists(RoleError):
    pass


class RoleNotFound(RoleError):
    pass


class SystemRole(RoleError):
    pass


class ScriptNotAllowed(DomainError):
    pass
