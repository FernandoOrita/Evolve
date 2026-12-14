"""Migrations du schéma PostgreSQL (Alembic, dossier migrations/).

Le schéma n'est plus créé au démarrage de l'application : il est appliqué AVANT, par une étape
de déploiement, et l'application vérifie seulement qu'il est à jour.

    python -m database.migrate      applique les migrations manquantes (attend que la base réponde)
                                    à chaque schéma de DB_SCHEMAS ; ne fait rien si STORAGE=json
    alembic upgrade head            même chose, avec l'outil Alembic directement
    alembic -x schemas=tenant4 upgrade head     un ou plusieurs schémas précis (créés s'ils manquent)

Pourquoi : créer le schéma au démarrage, c'est du DDL lancé par chaque worker, sous un verrou,
sans historique ni retour arrière. Avec des migrations versionnées, chaque changement est
relu, rejouable, et appliqué une seule fois.
"""

from __future__ import annotations

import sys
import time

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.engine import URL, Engine
from sqlalchemy.exc import OperationalError

from database import BACKEND_DIR, app_schema, migration_schemas, postgres_url, storage_kind

ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


class SchemaNotReadyError(RuntimeError):
    """La base n'a pas le schéma attendu par ce code : lancer les migrations."""


def alembic_config(url: str | URL | None = None, schemas: list[str] | None = None) -> Config:
    config = Config(str(ALEMBIC_INI))
    if url is not None:
        config.attributes["url"] = url
    if schemas:
        config.attributes["schemas"] = schemas
    return config


def head_revision() -> str:
    """Dernière migration connue du code (ex. « 0002 »)."""
    return ScriptDirectory.from_config(alembic_config()).get_current_head()


def upgrade(url: str | URL | None = None, schemas: list[str] | None = None) -> None:
    """Applique les migrations manquantes à chaque schéma (DB_SCHEMAS par défaut), en créant
    ceux qui n'existent pas. Sans effet sur un schéma déjà à jour."""
    command.upgrade(alembic_config(url, schemas), "head")


def check_schema(engine: Engine, schema: str = "public") -> None:
    """Appelé au démarrage de l'application : refuse de démarrer sur un schéma absent ou en retard,
    plutôt que d'échouer plus tard, requête par requête."""
    expected = head_revision()
    table = f'"{schema}".alembic_version'   # nom validé par parse_schemas
    with engine.connect() as conn:
        exists = conn.execute(text("SELECT to_regclass(:t) IS NOT NULL"), {"t": table}).scalar_one()
        current = conn.execute(text(f"SELECT version_num FROM {table}")).scalar() if exists else None
    if current != expected:
        found = current or "aucune"
        raise SchemaNotReadyError(
            f"Schéma PostgreSQL « {schema} » pas à jour (version {found}, attendue {expected}). "
            "Lancer d'abord : python -m database.migrate   (ou : alembic upgrade head)"
        )


def main(attempts: int = 30, delay: float = 2.0) -> int:
    if storage_kind() != "postgres":
        print("[migrate] STORAGE n'est pas postgres : aucune migration", flush=True)
        return 0
    for attempt in range(1, attempts + 1):
        try:
            schemas = migration_schemas()
            upgrade(postgres_url(), schemas)
            print(f"[migrate] schémas à jour (version {head_revision()}) : {', '.join(schemas)}", flush=True)
            return 0
        except OperationalError:
            # connexion refusée : la base peut démarrer plus lentement que le conteneur de l'API
            if attempt == attempts:
                raise
            print(f"[migrate] base pas prête, nouvel essai {attempt}/{attempts}…", flush=True)
            time.sleep(delay)
    return 1


if __name__ == "__main__":
    sys.exit(main())
