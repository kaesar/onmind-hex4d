"""Inbound HTTP adapter: Django-Bolt routes.

Handlers translate HTTP concerns (status codes, validation) to/from the hexagon
through the input ports supplied by the composition root. They contain no
business logic — only orchestration and error mapping.
"""
from __future__ import annotations

import json
import logging

from django_bolt import BoltAPI
from django_bolt.exceptions import HTTPException
from django_bolt.request import Request
from django_bolt.responses import HTML
from graphql import graphql as execute_graphql

from core.application.dto.base import (
    CreateRoleRequest,
    ExecuteScriptRequest,
    SendEmailRequest,
    UpdateRoleRequest,
)
from core.infrastructure.configuration.container import get_container
from core.infrastructure.graphql.graphiql import GRAPHIQL_HTML
from core.infrastructure.graphql.schema import get_schema
from core.transverse.errors import DomainErrorTranslator

api = BoltAPI()
logger = logging.getLogger(__name__)
translator = DomainErrorTranslator()


def _handle(error: Exception) -> HTTPException:
    mapping = translator.translate(error)
    return HTTPException(status_code=mapping.status, detail=mapping.message, extra={"code": mapping.code})


# ---- Health ---------------------------------------------------------------

@api.get("/api/v1/health")
async def health() -> dict:
    return {"status": "UP", "service": "hex4d"}


@api.get("/api/v1/info")
async def info() -> dict:
    return {
        "name": "hex4d",
        "version": "0.1.0",
        "description": "Django-Bolt app template with Hexagonal Architecture",
        "base_path": "/api/v1",
    }


# ---- Roles ----------------------------------------------------------------

@api.post("/api/v1/roles")
async def create_role(payload: CreateRoleRequest) -> dict:
    try:
        role = await get_container().role_service_port().create_role(payload.name)
        return {"data": role}
    except Exception as error:
        raise _handle(error) from error


@api.get("/api/v1/roles")
async def list_roles() -> dict:
    try:
        roles = await get_container().role_service_port().get_all_roles()
        return {"data": roles}
    except Exception as error:
        raise _handle(error) from error


@api.get("/api/v1/roles/{role_id}")
async def get_role(role_id: int) -> dict:
    try:
        role = await get_container().role_service_port().get_role_by_id(role_id)
        if role is None:
            raise HTTPException(status_code=404, detail=f"Role with ID {role_id} not found")
        return {"data": role}
    except HTTPException:
        raise
    except Exception as error:
        raise _handle(error) from error


@api.put("/api/v1/roles/{role_id}")
async def update_role(role_id: int, payload: UpdateRoleRequest) -> dict:
    try:
        role = await get_container().role_service_port().update_role(role_id, payload.name)
        return {"data": role}
    except Exception as error:
        raise _handle(error) from error


@api.delete("/api/v1/roles/{role_id}")
async def delete_role(role_id: int) -> dict:
    try:
        await get_container().role_service_port().delete_role(role_id)
        return {"data": None}
    except Exception as error:
        raise _handle(error) from error


@api.get("/api/v1/roles/search")
async def search_roles(name: str = "") -> dict:
    try:
        roles = await get_container().role_service_port().search_roles(name)
        return {"data": roles}
    except Exception as error:
        raise _handle(error) from error


@api.get("/api/v1/roles/count")
async def role_count() -> dict:
    try:
        count = await get_container().role_service_port().get_role_count()
        return {"data": {"count": count}}
    except Exception as error:
        raise _handle(error) from error


# ---- Scripts --------------------------------------------------------------

@api.post("/api/v1/scripts/execute")
async def execute_script(payload: ExecuteScriptRequest) -> dict:
    try:
        result = await get_container().execute_script_port().execute_script(payload.script)
        return {"data": result}
    except Exception as error:
        raise _handle(error) from error


# ---- Store (S3) -----------------------------------------------------------

@api.get("/api/v1/store/items")
async def list_store_items(bucket: str = "") -> dict:
    try:
        items = await get_container().list_store_port().list_items(bucket)
        return {"data": items}
    except Exception as error:
        raise _handle(error) from error


# ---- Notifications (email) ------------------------------------------------

@api.post("/api/v1/notifications/email")
async def send_email(payload: SendEmailRequest) -> dict:
    try:
        await get_container().send_email_port().send_email(payload)
        return {"data": {"sent": True}}
    except Exception as error:
        raise _handle(error) from error


# ---- GraphQL (BFF over XDB ABC) -------------------------------------------

@api.post("/graphql")
async def graphql(request: Request) -> dict:
    if not get_container().is_graphql_enabled():
        raise HTTPException(status_code=404, detail="GraphQL is disabled")
    try:
        body = json.loads(request.body) if request.body else {}
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON body") from None
    query = body.get("query")
    if not query:
        raise HTTPException(status_code=400, detail="Missing 'query' in request body")
    result = await execute_graphql(
        get_schema(),
        query,
        variable_values=body.get("variables"),
        operation_name=body.get("operationName"),
    )
    payload: dict = {"data": result.data}
    if result.errors:
        payload["errors"] = [{"message": str(error)} for error in result.errors]
    return payload


@api.get("/graphiql")
async def graphiql() -> HTML:
    return HTML(GRAPHIQL_HTML)
