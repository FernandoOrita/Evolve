"""Accès aux données : quel stockage (STORAGE), comment s'y connecter, et le schéma attendu.

    STORAGE=json      fichier DATA_FILE (par défaut) : itérations 1 et 2, développement
    STORAGE=postgres  POSTGRES_HOST/PORT/DB/USER/PASSWORD (ou DATABASE_URL) : itération 3, production

Contenu du paquet :
    json_file.py   lecture / écriture atomique du fichier JSON
    engine.py      moteur SQLAlchemy (pool de connexions) pour PostgreSQL
    migrate.py     migrations Alembic : appliquer (python -m database.migrate) et vérifier au démarrage

Schémas PostgreSQL (plusieurs clients dans une même base) :
    DB_SCHEMAS=tenant1,tenant2,tenant3   schémas créés et migrés (défaut : public)
    DB_SCHEMA=tenant2                    tenant par défaut (défaut : le premier de DB_SCHEMAS)
    X-Tenant-ID                         sélectionne un schéma autorisé par requête

SQLAlchemy n'est importé que si STORAGE=postgres : en mode json, aucun pilote de base n'est nécessaire.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

# backend/.env : STORAGE, POSTGRES_*… Une variable déjà définie (terminal, Docker) a priorité.
load_dotenv(BACKEND_DIR / ".env")

# Nom de schéma PostgreSQL accepté : lettres minuscules, chiffres, _ (jamais de guillemets ni d'espaces)
SCHEMA_NAME = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")

ALIASES = {"postgresql": "postgres", "pg": "postgres", "file": "json"}
SUPPORTED = ("json", "postgres")


def storage_kind(env: Mapping[str, str] = os.environ) -> str:
    kind = env.get("STORAGE", "json").strip().lower()
    kind = ALIASES.get(kind, kind)
    if kind not in SUPPORTED:
        raise ValueError(f"STORAGE={kind!r} non supporté. Valeurs possibles : {', '.join(SUPPORTED)}")
    return kind


def postgres_url(env: Mapping[str, str] = os.environ):
    """DATABASE_URL si défini, sinon construit à partir des variables POSTGRES_*."""
    from sqlalchemy.engine import URL

    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]
    return URL.create(
        "postgresql+psycopg",
        username=env.get("POSTGRES_USER", "evolve"),
        password=env.get("POSTGRES_PASSWORD", "evolve"),
        host=env.get("POSTGRES_HOST", "localhost"),
        port=int(env.get("POSTGRES_PORT", "5432")),
        database=env.get("POSTGRES_DB", "evolve"),
    )


def parse_schemas(value: str | None) -> list[str]:
    """« tenant1, tenant2 » -> ["tenant1", "tenant2"] (sans doublon, ordre gardé). Vide -> ["public"]."""
    schemas = list(dict.fromkeys(s.strip().lower() for s in (value or "").split(",") if s.strip()))
    for schema in schemas:
        if not SCHEMA_NAME.match(schema):
            raise ValueError(f"Nom de schéma invalide : {schema!r} (lettres minuscules, chiffres, _)")
    return schemas or ["public"]


def migration_schemas(env: Mapping[str, str] = os.environ) -> list[str]:
    """Schémas que les migrations créent et mettent à jour : DB_SCHEMAS=tenant1,tenant2,tenant3.
    Non défini : ["public"] (un seul schéma, le comportement par défaut de PostgreSQL)."""
    return parse_schemas(env.get("DB_SCHEMAS"))


def app_schema(env: Mapping[str, str] = os.environ) -> str:
    """Schéma servi par l'API : DB_SCHEMA, sinon le premier de DB_SCHEMAS, sinon public.
    Utilisé comme défaut lorsque la requête ne fournit pas X-Tenant-ID."""
    return parse_schemas(env.get("DB_SCHEMA"))[0] if env.get("DB_SCHEMA") else migration_schemas(env)[0]


def tenant_schemas(env: Mapping[str, str] = os.environ) -> list[str]:
    """Schémas que l'API peut sélectionner : DB_SCHEMAS et le schéma par défaut."""
    configured = env.get("DB_SCHEMAS")
    schemas = parse_schemas(configured) if configured and configured.strip() else []
    default = app_schema(env)
    if default not in schemas:
        schemas.append(default)
    return schemas


def request_schema(header: str | None, env: Mapping[str, str] = os.environ) -> str:
    """Valide X-Tenant-ID, ou retourne le schéma par défaut si le header est absent."""
    default = app_schema(env)
    if header is None:
        return default
    allowed = tenant_schemas(env)
    if header not in allowed:
        raise ValueError(f"Tenant {header!r} non configuré. Valeurs autorisées : {', '.join(allowed)}")
    return header


__all__ = [
    "BACKEND_DIR",
    "SUPPORTED",
    "app_schema",
    "migration_schemas",
    "parse_schemas",
    "postgres_url",
    "request_schema",
    "tenant_schemas",
    "storage_kind",
]
