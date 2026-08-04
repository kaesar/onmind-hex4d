"""Tests for the GraphQL schema built over an injected AbcSheetPort fake."""
from __future__ import annotations

from graphql import graphql as execute_graphql

from core.application.usecases.abc_use_case import AbcSheetUseCase
from core.domain.models.abc import AbcResponse
from core.infrastructure.graphql.schema import _build_schema
from tests.fakes import FakeAbc


def _make_schema() -> tuple:
    fake = FakeAbc(
        [
            AbcResponse(ok=True, status=200, message="OK", total=1, data=[{"kit01": "1", "kit02": "Orders"}]),
            AbcResponse(ok=True, status=200, message="OK", total=2, data=[{"kit01": "2", "kit02": "Products"}]),
        ]
    )
    return _build_schema(AbcSheetUseCase(fake)), fake


class TestGraphqlSchema:
    async def test_abc_sheet_query(self) -> None:
        schema, fake = _make_schema()
        result = await execute_graphql(
            schema,
            "query { abcSheet(show: \"kit01,kit02\", from: \"xykit\", some: \"sheet\") { ok status total data } }",
        )
        assert result.errors is None
        assert result.data == {
            "abcSheet": {
                "ok": True,
                "status": 200,
                "total": 1,
                "data": [{"kit01": "1", "kit02": "Orders"}],
            }
        }
        assert fake.calls[0].from_ == "xykit"
        assert fake.calls[0].some == "sheet"

    async def test_abc_sheets_batch_query(self) -> None:
        schema, _ = _make_schema()
        result = await execute_graphql(
            schema,
            """
            query {
              abcSheets(requests: [
                { show: "kit01,kit02", from: "customers", some: "sheet" }
                { show: "kit01,kit02", from: "inventory", some: "sheet" }
              ]) { ok total data }
            }
            """,
        )
        assert result.errors is None
        sheets = result.data["abcSheets"]
        assert len(sheets) == 2
        assert sheets[0]["total"] == 1
        assert sheets[1]["total"] == 2

    async def test_unknown_field_is_a_graphql_error(self) -> None:
        schema, _ = _make_schema()
        result = await execute_graphql(schema, "query { abcSheet { nope } }")
        assert result.errors is not None
        assert "cannot query field" in result.errors[0].message.lower()
