"""Choix du stockage par la variable d'environnement STORAGE.

    STORAGE=json      fichier DATA_FILE (par défaut)
    STORAGE=sqlite    fichier SQLITE_PATH
    STORAGE=postgres  POSTGRES_HOST/PORT/DB/USER/PASSWORD (ou DATABASE_URL)

    Désactivés (le code reste dans sql_storage.py, mongo_storage.py et dynamo_storage.py) :
    STORAGE=mysql     MYSQL_HOST/PORT/DATABASE/USER/PASSWORD (ou DATABASE_URL)
    STORAGE=mongodb   MONGO_URL, MONGO_DB
    STORAGE=dynamodb  AWS_REGION, DYNAMODB_ENDPOINT (DynamoDB Local), DYNAMODB_TABLE_PREFIX

PostgreSQL est le stockage de production : requêtes indexées, réservation transactionnelle,
plusieurs workers. Les autres chargent tout le planning en mémoire (développement, démos).

Les pilotes sont importés seulement pour le stockage choisi : en mode json, ni SQLAlchemy
ni pymongo ni boto3 ne sont nécessaires.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from .base import AgentPage, AgentRef, Storage

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ALIASES = {"postgresql": "postgres", "pg": "postgres", "file": "json"}
# ALIASES.update({"mongo": "mongodb", "dynamo": "dynamodb"})
SUPPORTED = ("json", "sqlite", "postgres")
# SUPPORTED = ("json", "sqlite", "postgres", "mysql", "mongodb", "dynamodb")


def storage_kind(env: Mapping[str, str] = os.environ) -> str:
    kind = env.get("STORAGE", "json").strip().lower()
    kind = ALIASES.get(kind, kind)
    if kind not in SUPPORTED:
        raise ValueError(f"STORAGE={kind!r} non supporté. Valeurs possibles : {', '.join(SUPPORTED)}")
    return kind


def sql_url(kind: str, env: Mapping[str, str] = os.environ):
    from sqlalchemy.engine import URL

    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]
    if kind == "sqlite":
        path = Path(env.get("SQLITE_PATH", "data/evolve.db"))
        path = path if path.is_absolute() else PROJECT_ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        return URL.create("sqlite", database=str(path))
    if kind == "postgres":
        return URL.create(
            "postgresql+psycopg",
            username=env.get("POSTGRES_USER", "evolve"),
            password=env.get("POSTGRES_PASSWORD", "evolve"),
            host=env.get("POSTGRES_HOST", "localhost"),
            port=int(env.get("POSTGRES_PORT", "5432")),
            database=env.get("POSTGRES_DB", "evolve"),
        )
    return URL.create(
        "mysql+pymysql",
        username=env.get("MYSQL_USER", "evolve"),
        password=env.get("MYSQL_PASSWORD", "evolve"),
        host=env.get("MYSQL_HOST", "localhost"),
        port=int(env.get("MYSQL_PORT", "3306")),
        database=env.get("MYSQL_DATABASE", "evolve"),
        query={"charset": "utf8mb4"},
    )


def create_storage(env: Mapping[str, str] = os.environ) -> Storage:
    kind = storage_kind(env)

    if kind == "json":
        from .json_storage import JsonStorage
        return JsonStorage()

    if kind == "postgres":
        from .postgres_storage import PostgresStorage   # stockage optimisé pour la production
        return PostgresStorage(sql_url(kind, env))

    if kind == "sqlite":   # if kind in ("sqlite", "mysql"):
        from .sql_storage import SqlStorage
        return SqlStorage(kind, sql_url(kind, env))

    # --- Désactivés : mysql, mongodb, dynamodb ---
    # if kind == "mongodb":
    #     from .mongo_storage import MongoStorage
    #     return MongoStorage(env.get("MONGO_URL", "mongodb://localhost:27017"), env.get("MONGO_DB", "evolve"))
    #
    # if kind == "dynamodb":
    #     from .dynamo_storage import DynamoStorage
    #     return DynamoStorage(
    #         region=env.get("AWS_REGION", "ca-central-1"),
    #         table_prefix=env.get("DYNAMODB_TABLE_PREFIX", "evolve_"),
    #         endpoint_url=env.get("DYNAMODB_ENDPOINT") or None,
    #     )

    raise ValueError(f"STORAGE={kind!r} non géré")


__all__ = ["SUPPORTED", "AgentPage", "AgentRef", "Storage", "create_storage", "storage_kind"]
