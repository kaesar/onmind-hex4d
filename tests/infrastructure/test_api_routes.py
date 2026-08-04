"""End-to-end tests through the BoltAPI inbound adapter."""
from __future__ import annotations

import pytest
from django_bolt.testing.client import TestClient

from core.infrastructure.api.routes import api


@pytest.fixture
def client() -> TestClient:
    with TestClient(api, raise_server_exceptions=True) as test_client:
        yield test_client


class TestHealth:
    def test_health(self, client: TestClient) -> None:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["status"] == "UP"


@pytest.mark.django_db
class TestRoles:
    def test_crud_flow(self, client: TestClient) -> None:
        created = client.post("/api/v1/roles", json={"name": "DEVELOPER"})
        assert created.status_code == 200
        role_id = created.json()["data"]["id"]

        listed = client.get("/api/v1/roles")
        assert len(listed.json()["data"]) == 1

        searched = client.get("/api/v1/roles/search", params={"name": "DEV"})
        assert searched.json()["data"][0]["name"] == "DEVELOPER"

        updated = client.put(f"/api/v1/roles/{role_id}", json={"name": "SENIOR"})
        assert updated.json()["data"]["name"] == "SENIOR"
        assert updated.json()["data"]["id"] == role_id

        assert client.delete(f"/api/v1/roles/{role_id}").status_code == 200
        assert client.get("/api/v1/roles/count").json()["data"]["count"] == 0

    def test_duplicate_returns_conflict(self, client: TestClient) -> None:
        client.post("/api/v1/roles", json={"name": "DEVELOPER"})
        duplicate = client.post("/api/v1/roles", json={"name": "DEVELOPER"})
        assert duplicate.status_code == 409

    def test_system_role_protected(self, client: TestClient) -> None:
        created = client.post("/api/v1/roles", json={"name": "ADMIN"})
        assert created.status_code == 200
        assert created.json()["data"]["is_system_role"] is True
        assert client.delete(f"/api/v1/roles/{created.json()['data']['id']}").status_code == 403


class TestScripts:
    def test_execute_allowed_script(self, client: TestClient) -> None:
        response = client.post("/api/v1/scripts/execute", json={"script": "hello.js"})
        assert response.status_code == 200
        assert "Hello from QuickJS" in response.json()["data"]["output"]

    def test_unknown_script_forbidden(self, client: TestClient) -> None:
        response = client.post("/api/v1/scripts/execute", json={"script": "evil.js"})
        assert response.status_code == 403
