"""Fixtures partagées par tous les tests."""

from __future__ import annotations

import os
from datetime import date, datetime, timezone

import pytest

# Les tests de l'API utilisent toujours le stockage JSON (fichier temporaire), même si .env
# choisit une base de données. Défini avant l'import de app (load_dotenv n'écrase pas).
os.environ["STORAGE"] = "json"

# Bases de test (TEST_POSTGRES_URL…) lues dans backend/.env. Seules les variables TEST_* sont reprises ;
# une valeur déjà définie dans le terminal ($env:TEST_POSTGRES_URL) a priorité.
from pathlib import Path

from dotenv import dotenv_values

for _key, _value in dotenv_values(Path(__file__).resolve().parent.parent / ".env").items():
    if _key.startswith("TEST_") and _value and _key not in os.environ:
        os.environ[_key] = _value

from Models import Agent, Assignment, Qualification, Schedule, Shift


def utc(year: int, month: int, day: int, hour: int = 0) -> datetime:
    return datetime(year, month, day, hour, tzinfo=timezone.utc)


def make_agent(agent_id: str, name: str, quals: dict[str, date]) -> Agent:
    """Agent avec ses qualifications : {"GUARD_LICENSE": date(2027, 1, 1), ...}"""
    return Agent(
        id=agent_id,
        name=name,
        qualifications=[Qualification(agent_id=agent_id, code=c, expires_on=d) for c, d in quals.items()],
    )


@pytest.fixture
def scenario() -> Schedule:
    """Le scénario de l'énoncé, construit en Python (aucun fichier, aucun JSON)."""
    return Schedule(
        agents=[
            make_agent("agt_1", "Jordan Reyes", {"GUARD_LICENSE": date(2027, 3, 31), "FIRST_AID": date(2026, 11, 30)}),
            make_agent("agt_2", "Priya Nadeau", {"GUARD_LICENSE": date(2026, 8, 31)}),
            make_agent("agt_3", "Marc Tremblay", {"GUARD_LICENSE": date(2028, 1, 15), "CROWD_CONTROL": date(2027, 6, 30)}),
        ],
        shifts=[
            Shift("shf_1", "Warehouse 3, Dorval", utc(2026, 9, 15, 22), utc(2026, 9, 16, 6), ["GUARD_LICENSE"], 2),
            Shift("shf_2", "Bell Centre, Montreal", utc(2026, 9, 15, 23), utc(2026, 9, 16, 3),
                  ["GUARD_LICENSE", "CROWD_CONTROL"], 1),
        ],
        assignments=[Assignment("asg_1", "shf_1", "agt_1")],
    )
