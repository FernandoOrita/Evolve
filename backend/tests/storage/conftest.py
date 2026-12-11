"""Fixtures des tests de stockage.

`storage` est paramétrée : chaque test du contrat tourne sur CHAQUE stockage disponible.
- json et sqlite : toujours (fichiers temporaires) ; sqlite demande sqlalchemy.
- postgres, mysql, mongodb, dynamodb : seulement si la variable TEST_* correspondante est définie,
  par exemple avec les conteneurs de docker compose :
      $env:TEST_POSTGRES_URL = "postgresql+psycopg://evolve:evolve@localhost:5432/evolve_test"
      $env:TEST_MYSQL_URL    = "mysql+pymysql://evolve:evolve@localhost:3306/evolve_test"
      $env:TEST_MONGO_URL    = "mongodb://localhost:27017"
      $env:TEST_DYNAMODB_ENDPOINT = "http://localhost:8000"
  ATTENTION : ces tests effacent le contenu de la base visée. Utiliser une base de test.
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import pytest

from Models import Agent, Schedule

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "data.json"

BACKENDS = [
    "json",
    "sqlite",
    pytest.param("postgres", marks=pytest.mark.db),
    # Désactivés (json | postgres seulement) :
    # pytest.param("mysql", marks=pytest.mark.db),
    # pytest.param("mongodb", marks=pytest.mark.db),
    # pytest.param("dynamodb", marks=pytest.mark.db),
]


def make_storage(kind: str, tmp_path: Path, monkeypatch):
    """Retourne (stockage, fonction de nettoyage). Ignore le test si la base n'est pas configurée."""
    if kind == "json":
        from Storage.json_storage import JsonStorage
        monkeypatch.setenv("DATA_FILE", str(tmp_path / "data.json"))
        return JsonStorage(), lambda: None

    if kind == "sqlite":
        pytest.importorskip("sqlalchemy")
        from Storage.sql_storage import SqlStorage
        storage = SqlStorage("sqlite", f"sqlite:///{(tmp_path / 'evolve.db').as_posix()}")
        return storage, storage.engine.dispose   # libère le fichier (Windows)

    if kind in ("postgres", "mysql"):
        url = os.getenv(f"TEST_{kind.upper()}_URL")
        if not url:
            pytest.skip(f"TEST_{kind.upper()}_URL non défini")
        if kind == "postgres":
            from Storage.postgres_storage import PostgresStorage
            storage = PostgresStorage(url)
        else:
            from Storage.sql_storage import SqlStorage
            storage = SqlStorage(kind, url)
        storage.replace_all(Schedule())   # part d'une base vide

        def cleanup() -> None:
            storage.replace_all(Schedule())
            storage.engine.dispose()
        return storage, cleanup

    if kind == "mongodb":
        url = os.getenv("TEST_MONGO_URL")
        if not url:
            pytest.skip("TEST_MONGO_URL non défini")
        from Storage.mongo_storage import MongoStorage
        storage = MongoStorage(url, f"evolve_test_{uuid.uuid4().hex[:8]}")
        return storage, lambda: storage.client.drop_database(storage.database)

    endpoint = os.getenv("TEST_DYNAMODB_ENDPOINT")
    if not endpoint:
        pytest.skip("TEST_DYNAMODB_ENDPOINT non défini")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", os.getenv("AWS_ACCESS_KEY_ID", "local"))
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", os.getenv("AWS_SECRET_ACCESS_KEY", "local"))
    from Storage.dynamo_storage import DynamoStorage
    storage = DynamoStorage("ca-central-1", f"test_{uuid.uuid4().hex[:8]}_", endpoint)

    def drop_tables() -> None:
        for table in storage.tables.values():
            table.delete()
    return storage, drop_tables


@pytest.fixture(params=BACKENDS)
def storage(request, tmp_path, monkeypatch):
    """Chaque test qui l'utilise tourne une fois par stockage."""
    value, cleanup = make_storage(request.param, tmp_path, monkeypatch)
    yield value
    cleanup()


@pytest.fixture(params=["json", "sqlite"])
def local_storage(request, tmp_path, monkeypatch):
    """Seulement les stockages locaux (fichiers), pour les tests de seed.py."""
    value, cleanup = make_storage(request.param, tmp_path, monkeypatch)
    yield value
    cleanup()


@pytest.fixture
def seed_schedule() -> Schedule:
    return Schedule.from_dict(json.loads(FIXTURE.read_text(encoding="utf-8")))


def same(schedule: Schedule) -> Schedule:
    """Planning comparable : l'ordre des qualifications d'un agent n'a pas de sens métier
    (la classe n'a pas de champ d'ordre), et une base SQL peut les rendre dans un autre ordre."""
    return Schedule(
        agents=[Agent(a.id, a.name, sorted(a.qualifications, key=lambda q: q.code)) for a in schedule.agents],
        shifts=schedule.shifts,
        assignments=schedule.assignments,
    )
