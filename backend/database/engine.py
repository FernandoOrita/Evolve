"""Moteur SQLAlchemy pour PostgreSQL : un pool de connexions par processus (worker gunicorn)."""

from __future__ import annotations

import os

from sqlalchemy import create_engine as sa_create_engine
from sqlalchemy.engine import URL, Engine, make_url


def create_engine(url: str | URL, schema: str | None = None) -> Engine:
    """pool_pre_ping : une connexion coupée (redémarrage de la base) est remplacée au lieu d'échouer.
    Taille du pool : DB_POOL_SIZE + DB_MAX_OVERFLOW connexions au plus, PAR worker
    (workers x (pool + overflow) doit rester sous max_connections de PostgreSQL).

    schema : chaque connexion du pool démarre avec search_path = <schema>, public. Les requêtes
    (non qualifiées : « FROM agents ») lisent alors les tables de ce schéma ; public reste
    visible pour l'extension btree_gist."""
    connect_args = {"options": f"-csearch_path={schema},public"} if schema and schema != "public" else {}
    return sa_create_engine(
        make_url(url),
        connect_args=connect_args,
        pool_pre_ping=True,
        pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
        max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "5")),
    )
