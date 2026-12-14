from __future__ import annotations

import pytest

from app import create_app
from database import request_schema
from repositories.postgres_repository import PostgresRepository


@pytest.mark.parametrize(
    ("header", "env", "expected"),
    [
        ("tenant2", {"DB_SCHEMAS": "tenant1,tenant2"}, "tenant2"),
        (None, {"DB_SCHEMA": "tenant2", "DB_SCHEMAS": "tenant1,tenant2"}, "tenant2"),
        (None, {"DB_SCHEMAS": "tenant1,tenant2"}, "tenant1"),
        (None, {}, "public"),
    ],
)
def test_request_schema_uses_header_then_configured_default(header, env, expected):
    assert request_schema(header, env) == expected


def test_request_schema_rejects_unconfigured_tenant():
    with pytest.raises(ValueError, match="non configuré"):
        request_schema("tenant3", {"DB_SCHEMAS": "tenant1,tenant2"})


def test_storage_route_uses_header_tenant_and_resets_after_request(monkeypatch):
    monkeypatch.setenv("DB_SCHEMAS", "tenant1,tenant2")
    monkeypatch.delenv("DB_SCHEMA", raising=False)
    repository = PostgresRepository("postgresql+psycopg://user:password@localhost/evolve", schema="tenant1")
    app = create_app(repository)

    try:
        response = app.test_client().get("/api/storage", headers={"X-Tenant-ID": "tenant2"})
        fallback_response = app.test_client().get("/api/storage")

        assert response.status_code == 200
        assert response.json["type"] == "postgres"
        assert response.json["label"] == "PostgreSQL"
        assert response.json["tenant"] == "tenant2"
        assert "(schéma tenant2)" in response.json["location"]
        assert "(schéma tenant1)" in fallback_response.json["location"]
        assert fallback_response.json["tenant"] == "tenant1"
        assert repository.schema == "tenant1"
    finally:
        repository.engine.dispose()


def test_storage_route_rejects_unconfigured_tenant(monkeypatch):
    monkeypatch.setenv("DB_SCHEMAS", "tenant1,tenant2")
    monkeypatch.delenv("DB_SCHEMA", raising=False)
    repository = PostgresRepository("postgresql+psycopg://user:password@localhost/evolve", schema="tenant1")
    app = create_app(repository)

    try:
        response = app.test_client().get("/api/storage", headers={"X-Tenant-ID": "tenant3"})

        assert response.status_code == 400
        assert "non configuré" in response.json["error"]
    finally:
        repository.engine.dispose()
