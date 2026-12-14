"""Point d'entrée d'Alembic : à quelle base se connecter et comment exécuter les migrations.

URL : celle passée par le code (config.attributes["url"], utilisé par database.migrate et les tests),
sinon celle de l'application (DATABASE_URL ou POSTGRES_*, lus dans backend/.env).

Pas de modèles SQLAlchemy déclaratifs (pas d'autogenerate) : les migrations sont écrites en SQL,
parce que le schéma utilise des fonctions propres à PostgreSQL (EXCLUDE USING gist, tstzrange).
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import text

from database import postgres_url
from database.engine import create_engine

# Un seul processus migre à la fois (plusieurs conteneurs peuvent démarrer ensemble)
MIGRATION_LOCK_ID = 74_210_001

config = context.config
if config.config_file_name and not config.attributes.get("url"):
    fileConfig(config.config_file_name, disable_existing_loggers=False)   # journal de la commande alembic


def database_url():
    return config.attributes.get("url") or postgres_url()


def run_migrations_offline() -> None:
    """alembic upgrade head --sql : affiche le SQL sans se connecter (revue par un DBA)."""
    context.configure(url=str(database_url()), literal_binds=True, transaction_per_migration=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url())
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, transaction_per_migration=True)
            with context.begin_transaction():
                # verrou de session : libéré à la fermeture de la connexion
                connection.execute(text("SELECT pg_advisory_lock(:id)"), {"id": MIGRATION_LOCK_ID})
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
