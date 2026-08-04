"""Mapping between domain errors and HTTP responses.

Django-Bolt handlers catch domain exceptions and translate them here, keeping
the hexagon itself free of HTTP concerns (mirrors hex4w GlobalErrorHandler).
"""
from __future__ import annotations

from dataclasses import dataclass

from django.http import HttpResponse, JsonResponse

from core.domain.exceptions.domain_errors import (
    RoleAlreadyExists,
    RoleNotFound,
    ScriptNotAllowed,
    SystemRole,
)


@dataclass(frozen=True)
class ErrorMapping:
    status: int
    code: str
    message: str


class DomainErrorTranslator:
    """Translates a domain exception into a structured error payload."""

    def translate(self, error: Exception) -> ErrorMapping:
        if isinstance(error, RoleNotFound):
            return ErrorMapping(404, "ROLE_NOT_FOUND", str(error))
        if isinstance(error, RoleAlreadyExists):
            return ErrorMapping(409, "ROLE_ALREADY_EXISTS", str(error))
        if isinstance(error, SystemRole):
            return ErrorMapping(403, "SYSTEM_ROLE", str(error))
        if isinstance(error, ScriptNotAllowed):
            return ErrorMapping(403, "SCRIPT_NOT_ALLOWED", str(error))
        if isinstance(error, ValueError):
            return ErrorMapping(400, "VALIDATION_ERROR", str(error))
        return ErrorMapping(500, "INTERNAL_ERROR", "Internal server error")

    def to_response(self, error: Exception) -> HttpResponse:
        mapping = self.translate(error)
        payload = {"error": {"code": mapping.code, "message": mapping.message}}
        return JsonResponse(payload, status=mapping.status)
