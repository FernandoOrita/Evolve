"""Point d'entrée d'Alembic : à quelle base se connecter, quels schémas migrer, et comment.

URL : celle passée par le code (config.attributes["url"], utilisé par database.migrate et les tests),
sinon celle de l'application (DATABASE_URL ou POSTGRES_*, lus dans backend/.env).

Schémas (un par client, dans la même base), par ordre de priorité :
    alembic -x schemas=tenant1,tenant2 upgrade head    ligne de commande
    config.attributes["schemas"]                       appel depuis le code (database.migrate.upgrade)
    DB_SCHEMAS=tenant1,tenant2,tenant3                 backend/.env
    (rien)                                             public seulement
Pour chaque schéma : CREATE SCHEMA IF NOT EXISTS, puis les migrations manquantes, avec une table
alembic_version PROPRE au schéma. Un schéma ajouté à la liste repart donc de 0001, un schéma en
retard ne rattrape que ce qui lui manque.

Le SQL des migrations ne nomme jamais le schéma (« CREATE TABLE agents ») : c'est le search_path
de la connexion (<schema>, public) qui décide où les objets sont créés.

Pas de modèles SQLAlchemy déclaratifs (pas d'autogenerate) : les migrations sont écrites en SQL,
parce que le schéma utilise des fonctions propres à PostgreSQL (EXCLUDE USING gist, tstzrange).
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import text

from database import migration_schemas, parse_schemas, postgres_url
from database.engine import create_engine

# Un seul processus migre à la fois (plusieurs conteneurs peuvent démarrer ensemble)
MIGRATION_LOCK_ID = 74_210_001

# Extension commune à toute la base : installée une fois dans public (visible depuis chaque schéma
# grâce au search_path), sinon elle serait créée dans le premier schéma migré et invisible des autres.
SHARED_EXTENSIONS = "CREATE EXTENSION IF NOT EXISTS btree_gist SCHEMA public"

config = context.config
if config.config_file_name and not config.attributes.get("url"):
    fileConfig(config.config_file_name, disable_existing_loggers=False)   # journal de la commande alembic


def database_url():
    return config.attributes.get("url") or postgres_url()


def target_schemas() -> list[str]:
    cli = context.get_x_argument(as_dictionary=True).get("schemas")
    if cli:
        return parse_schemas(cli)
    if config.attributes.get("schemas"):
        return list(config.attributes["schemas"])
    return migration_schemas()


def search_path(schema: str) -> str:
    return "public" if schema == "public" else f'"{schema}", public'   # nom déjà validé (parse_schemas)


def run_migrations_offline() -> None:
    """alembic upgrade head --sql : affiche le SQL sans se connecter (revue par un DBA)."""
    for schema in target_schemas():
        context.configure(
            url=str(database_url()),
            literal_binds=True,
            transaction_per_migration=True,
            version_table_schema=schema,
        )
        with context.begin_transaction():
            context.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            context.execute(f"SET search_path TO {search_path(schema)}")
            context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url())
    try:
        with engine.connect() as connection:
            # verrou de SESSION : tenu pendant tous les schémas, libéré à la fermeture de la connexion
            connection.execute(text("SELECT pg_advisory_lock(:id)"), {"id": MIGRATION_LOCK_ID})
            connection.execute(text(SHARED_EXTENSIONS))
            connection.commit()

            for schema in target_schemas():
                connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
                connection.execute(text(f"SET search_path TO {search_path(schema)}"))
                connection.commit()   # le SET (niveau session) reste actif pour la suite
                connection.dialect.default_schema_name = schema

                context.configure(
                    connection=connection,
                    transaction_per_migration=True,
                    version_table_schema=schema,   # alembic_version propre à ce schéma
                )
                with context.begin_transaction():
                    context.run_migrations()
                connection.commit()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
