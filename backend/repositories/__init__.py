"""Dépôts (repositories) : lecture et écriture du planning, selon STORAGE.

    JsonRepository       fichier JSON (DATA_FILE) : tout en mémoire, 1 seul worker
    PostgresRepository   PostgreSQL : requêtes indexées, réservation transactionnelle, plusieurs workers

Le pilote PostgreSQL n'est importé que si STORAGE=postgres.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from database import app_schema, postgres_url, storage_kind, tenant_schemas

from .base import LoadAllRepository, ScheduleRepository


def create_repository(env: Mapping[str, str] = os.environ, check_schema: bool = True) -> ScheduleRepository:
    """Le dépôt choisi par STORAGE. En PostgreSQL, refuse de démarrer si la base n'est pas à la
    dernière migration (SchemaNotReadyError) : lancer d'abord python -m database.migrate."""
    if storage_kind(env) == "postgres":
        from database.migrate import check_schema as verify

        from .postgres_repository import PostgresRepository

        repository = PostgresRepository(postgres_url(env), schema=app_schema(env))
        if check_schema:
            for schema in tenant_schemas(env):
                verify(repository.engine, schema)
        return repository

    from .json_repository import JsonRepository
    return JsonRepository()


__all__ = ["LoadAllRepository", "ScheduleRepository", "create_repository"]
