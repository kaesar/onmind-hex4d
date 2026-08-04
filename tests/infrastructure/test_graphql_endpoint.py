"""End-to-end tests for the /graphql and /graphiql HTTP endpoints."""
from __future__ import annotations

import pytest
from django_bolt.testing.client import TestClient

from core.application.usecases.abc_use_case import AbcSheetUseCase
from core.domain.models.abc import AbcResponse
from core.infrastructure.api.routes import api
from core.infrastructure.graphql.schema import _build_schema
from tests.fakes import FakeAbc

SHEET_QUERY = (
    'query { abcSheet(show: "kit01,kit02", from: "xykit", some: "sheet") { ok status total data } }'
)


@pytest.fixture
def client() -> TestClient:
    with TestClient(api, raise_server_exceptions=True) as test_client:
        yield test_client


@pytest.fixture
def fake_abc() -> FakeAbc:
    return FakeAbc(
        [
            AbcResponse(ok=True, status=200, message="OK", total=1, data=[{"kit01": "1", "kit02": "Orders"}]),
            AbcResponse(ok=True, status=200, message="OK", total=1, data=[{"kit01": "1", "kit02": "Orders"}]),
        ]
    )


@pytest.fixture
def graphql_schema(fake_abc, monkeypatch):
    schema = _build_schema(AbcSheetUseCase(fake_abc))
    monkeypatch.setattr("core.infrastructure.api.routes.get_schema", lambda: schema)
    return schema


class TestGraphqlEndpoint:
    def test_abc_sheet_query(self, client: TestClient, graphql_schema) -> None:
        response = client.post("/graphql", json={"query": SHEET_QUERY})
        assert response.status_code == 200
        body = response.json()
        assert "errors" not in body
        assert body["data"]["abcSheet"]["total"] == 1
        assert body["data"]["abcSheet"]["data"][0]["kit02"] == "Orders"

    def test_abc_sheets_batch_query(self, client: TestClient, graphql_schema) -> None:
        response = client.post(
            "/graphql",
            json={
                "query": (
                    "query { abcSheets(requests: ["
                    '{ show: "kit01", from: "customers", some: "sheet" },'
                    '{ show: "kit01", from: "inventory", some: "sheet" }]) { ok total } }'
                )
            },
        )
        assert response.status_code == 200
        assert response.json()["data"]["abcSheets"] == [{"ok": True, "total": 1}, {"ok": True, "total": 1}]

    def test_missing_query_returns_400(self, client: TestClient, graphql_schema) -> None:
        response = client.post("/graphql", json={"variables": {}})
        assert response.status_code == 400

    def test_invalid_body_returns_400(self, client: TestClient, graphql_schema) -> None:
        response = client.post("/graphql", content="{not json")
        assert response.status_code == 400

    def test_syntax_error_surfaces_in_errors(self, client: TestClient, graphql_schema) -> None:
        response = client.post("/graphql", json={"query": "query { abcSheet {"})
        assert response.status_code == 200
        assert response.json()["errors"]


class TestGraphiqlEndpoint:
    def test_serves_explorer(self, client: TestClient) -> None:
        response = client.get("/graphiql")
        assert response.status_code == 200
        assert "GraphiQL" in response.text
