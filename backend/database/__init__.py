"""Accès aux données : quel stockage (STORAGE), comment s'y connecter, et le schéma attendu.

    STORAGE=json      fichier DATA_FILE (par défaut) : itérations 1 et 2, développement
    STORAGE=postgres  POSTGRES_HOST/PORT/DB/USER/PASSWORD (ou DATABASE_URL) : itération 3, production

Contenu du paquet :
    json_file.py   lecture / écriture atomique du fichier JSON
    engine.py      moteur SQLAlchemy (pool de connexions) pour PostgreSQL
    migrate.py     migrations Alembic : appliquer (python -m database.migrate) et vérifier au démarrage

SQLAlchemy n'est importé que si STORAGE=postgres : en mode json, aucun pilote de base n'est nécessaire.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

# backend/.env : STORAGE, POSTGRES_*… Une variable déjà définie (terminal, Docker) a priorité.
load_dotenv(BACKEND_DIR / ".env")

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


__all__ = ["BACKEND_DIR", "SUPPORTED", "postgres_url", "storage_kind"]
