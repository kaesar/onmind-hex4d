"""GraphQL schema and resolvers for the XDB ABC API.

Equivalent of hex4w's ``AbcGraphqlResolver`` + ``schema.graphqls``. The schema
is built programmatically with ``graphql-core`` so it can be wired to any
``AbcSheetPort`` (real use case or test fake). Resolvers are async.
"""
from __future__ import annotations

from functools import lru_cache

from core.application.ports import AbcSheetPort
from core.application.usecases.abc_use_case import SheetRequest
from graphql import (
    GraphQLArgument,
    GraphQLBoolean,
    GraphQLField,
    GraphQLInputField,
    GraphQLInputObjectType,
    GraphQLInt,
    GraphQLList,
    GraphQLNonNull,
    GraphQLObjectType,
    GraphQLScalarType,
    GraphQLSchema,
    GraphQLString,
    value_from_ast,
)

JSON_SCALAR = GraphQLScalarType(
    name="JSON",
    description="Arbitrary JSON value",
    serialize=lambda value: value,
    parse_value=lambda value: value,
    parse_literal=lambda node, variables=None: value_from_ast(node, variables),
)


def _build_schema(abc_sheets: AbcSheetPort) -> GraphQLSchema:
    abc_sheet_input = GraphQLInputObjectType(
        "AbcSheetInput",
        fields={
            "show": GraphQLInputField(GraphQLString),
            "from": GraphQLInputField(GraphQLString),
            "some": GraphQLInputField(GraphQLString),
        },
    )

    abc_sheet_result = GraphQLObjectType(
        "AbcSheetResult",
        fields={
            "ok": GraphQLField(GraphQLBoolean),
            "status": GraphQLField(GraphQLInt),
            "message": GraphQLField(GraphQLString),
            "total": GraphQLField(GraphQLInt),
            "data": GraphQLField(JSON_SCALAR),
        },
    )

    async def resolve_abc_sheet(source, info, **args) -> dict:
        return await abc_sheets.sheet(
            show=args.get("show"),
            from_=args.get("from"),
            some=args.get("some"),
        )

    async def resolve_abc_sheets(source, info, **args) -> list[dict]:
        requests = [
            SheetRequest(show=r.get("show"), from_=r.get("from"), some=r.get("some"))
            for r in args.get("requests", [])
        ]
        return await abc_sheets.sheets(requests)

    query = GraphQLObjectType(
        "Query",
        fields={
            "abcSheet": GraphQLField(
                abc_sheet_result,
                args={
                    "show": GraphQLArgument(GraphQLString),
                    "from": GraphQLArgument(GraphQLString),
                    "some": GraphQLArgument(GraphQLString),
                },
                resolve=resolve_abc_sheet,
            ),
            "abcSheets": GraphQLField(
                GraphQLNonNull(GraphQLList(GraphQLNonNull(abc_sheet_result))),
                args={
                    "requests": GraphQLArgument(
                        GraphQLNonNull(GraphQLList(GraphQLNonNull(abc_sheet_input)))
                    ),
                },
                resolve=resolve_abc_sheets,
            ),
        },
    )

    return GraphQLSchema(query=query, types=[JSON_SCALAR])


@lru_cache
def get_schema() -> GraphQLSchema:
    from core.infrastructure.configuration.container import get_container

    return _build_schema(get_container().abc_sheet_port())


__all__ = ["get_schema", "JSON_SCALAR"]
