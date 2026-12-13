"""Choix du stockage par la variable d'environnement STORAGE.

    STORAGE=json      fichier DATA_FILE (par défaut) : itérations 1 et 2, développement
    STORAGE=postgres  POSTGRES_HOST/PORT/DB/USER/PASSWORD (ou DATABASE_URL) : itération 3, production

PostgreSQL est le stockage de production : requêtes indexées, réservation transactionnelle,
plusieurs workers. JSON charge tout le planning en mémoire.

Le pilote PostgreSQL est importé seulement si STORAGE=postgres : en mode json, SQLAlchemy
n'est pas nécessaire.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from .base import AgentPage, AgentRef, Storage

ALIASES = {"postgresql": "postgres", "pg": "postgres", "file": "json"}
SUPPORTED = ("json", "postgres")


def storage_kind(env: Mapping[str, str] = os.environ) -> str:
    kind = env.get("STORAGE", "json").strip().lower()
    kind = ALIASES.get(kind, kind)
    if kind not in SUPPORTED:
        raise ValueError(f"STORAGE={kind!r} non supporté. Valeurs possibles : {', '.join(SUPPORTED)}")
    return kind


def postgres_url(env: Mapping[str, str] = os.environ):
    from sqlalchemy.engine import URL, make_url

    if env.get("DATABASE_URL"):
        url = make_url(env["DATABASE_URL"])
        if url.drivername in {"postgres", "postgresql"}:
            return url.set(drivername="postgresql+psycopg")
        return url
    return URL.create(
        "postgresql+psycopg",
        username=env.get("POSTGRES_USER", "evolve"),
        password=env.get("POSTGRES_PASSWORD", "evolve"),
        host=env.get("POSTGRES_HOST", "localhost"),
        port=int(env.get("POSTGRES_PORT", "5432")),
        database=env.get("POSTGRES_DB", "evolve"),
    )


def create_storage(env: Mapping[str, str] = os.environ) -> Storage:
    if storage_kind(env) == "postgres":
        from .postgres_storage import PostgresStorage
        return PostgresStorage(postgres_url(env))

    from .json_storage import JsonStorage
    return JsonStorage()


__all__ = ["SUPPORTED", "AgentPage", "AgentRef", "Storage", "create_storage", "storage_kind"]
