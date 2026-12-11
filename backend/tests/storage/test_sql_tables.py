"""Les tables SQL sont générées depuis les classes du modèle (Schedule exclu)."""

from __future__ import annotations

import dataclasses

import pytest

pytest.importorskip("sqlalchemy")

from Models import Agent, Assignment, Qualification, Shift  # noqa: E402
from Storage.sql_storage import metadata  # noqa: E402


def colonnes(table_name: str) -> list[str]:
    return [c.name for c in metadata.tables[table_name].columns]


def champs(cls) -> list[str]:
    return [f.name for f in dataclasses.fields(cls)]


def test_une_table_par_classe_sans_schedule():
    assert set(metadata.tables) == {"agents", "qualifications", "shifts", "assignments"}


@pytest.mark.parametrize(
    ("table", "cls"),
    [("qualifications", Qualification), ("shifts", Shift), ("assignments", Assignment)],
)
def test_une_colonne_par_champ(table, cls):
    assert colonnes(table) == champs(cls)


def test_agent_qualifications_est_une_relation_pas_une_colonne():
    assert colonnes("agents") == ["id", "name"]
    assert "qualifications" in champs(Agent)
    fk = next(iter(metadata.tables["qualifications"].c.agent_id.foreign_keys))
    assert fk.target_fullname == "agents.id"


def test_cles_etrangeres_des_affectations():
    table = metadata.tables["assignments"]
    assert {fk.target_fullname for fk in table.foreign_keys} == {"shifts.id", "agents.id"}
