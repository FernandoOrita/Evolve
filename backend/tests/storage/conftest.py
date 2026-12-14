"""Fixtures des tests de stockage.

`storage` est paramétrée : chaque test du contrat tourne sur les deux stockages.
- json : toujours (fichier temporaire) ;
- postgres : seulement si TEST_POSTGRES_URL est défini (dans le terminal ou backend/.env), par exemple
      $env:TEST_POSTGRES_URL = "postgresql+psycopg://evolve:evolve@localhost:5433/evolve_test"
  ATTENTION : ces tests effacent le contenu de la base visée. Utiliser une base de test.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from models import Agent, Schedule

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "data.json"

BACKENDS = [
    "json",
    pytest.param("postgres", marks=pytest.mark.db),
]


def make_storage(kind: str, tmp_path: Path, monkeypatch):
    """Retourne (stockage, fonction de nettoyage). Ignore le test si PostgreSQL n'est pas configuré."""
    if kind == "json":
        from repositories.json_repository import JsonRepository
        monkeypatch.setenv("DATA_FILE", str(tmp_path / "data.json"))
        return JsonRepository(), lambda: None

    url = os.getenv("TEST_POSTGRES_URL")
    if not url:
        pytest.skip("TEST_POSTGRES_URL non défini")
    from database.migrate import upgrade
    from repositories.postgres_repository import PostgresRepository
    upgrade(url)                          # schéma à la dernière migration
    storage = PostgresRepository(url)
    storage.replace_all(Schedule())   # part d'une base vide

    def cleanup() -> None:
        storage.replace_all(Schedule())
        storage.engine.dispose()
    return storage, cleanup

@pytest.fixture(params=BACKENDS)
def storage(request, tmp_path, monkeypatch):
    """Chaque test qui l'utilise tourne une fois par stockage."""
    value, cleanup = make_storage(request.param, tmp_path, monkeypatch)
    yield value
    cleanup()


@pytest.fixture(params=["json"])
def local_storage(request, tmp_path, monkeypatch):
    """Stockage local (fichier temporaire), pour les tests de seed.py."""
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
