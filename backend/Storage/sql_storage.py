"""Stockage SQL simple (MySQL, SQLite) avec SQLAlchemy Core. PostgreSQL a son propre stockage optimisé
(postgres_storage.py).

Les tables sont GÉNÉRÉES À PARTIR DES CLASSES du dossier Models (Schedule exclu, c'est le
conteneur) : une table par classe, une colonne par champ de la dataclass.

    Agent          -> agents          (id, name)
    Qualification  -> qualifications  (agent_id -> agents.id, code, expires_on)
    Shift          -> shifts          (id, site, start, end, required_qualifications [JSON], headcount)
    Assignment     -> assignments     (id, shift_id -> shifts.id, agent_id -> agents.id)

Ajouter un champ à une de ces classes ajoute la colonne (pour une base neuve).
Agent.qualifications n'est pas une colonne : c'est la relation portée par qualifications.agent_id.

Une seule implémentation pour les trois bases : c'est l'URL de connexion qui choisit.
Les dates/heures sont enregistrées en UTC « naïf » (sans fuseau), parce que MySQL et SQLite ne
stockent pas le fuseau ; on le remet à la lecture.
"""

from __future__ import annotations

import dataclasses
import typing
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    func,
    insert,
    select,
)
from sqlalchemy.engine import URL, make_url

from Models import Agent, Assignment, Qualification, Schedule, Shift

from .base import LoadAllStorage

# Type Python du champ -> type de colonne SQL
SQL_TYPES: dict[Any, Any] = {str: String(200), int: Integer, date: Date, datetime: DateTime, list[str]: JSON}


def table_from_class(
    metadata: MetaData,
    name: str,
    cls: type,
    primary_key: list[str],
    foreign_keys: dict[str, str] | None = None,
) -> Table:
    """Construit la table SQL d'une dataclass : une colonne par champ de type simple.

    Les champs qui contiennent d'autres modèles (ex. Agent.qualifications) sont ignorés :
    ils sont stockés dans leur propre table, reliée par une clé étrangère.
    """
    foreign_keys = foreign_keys or {}
    hints = typing.get_type_hints(cls)   # résout les annotations écrites en texte (from __future__)
    columns = []
    for f in dataclasses.fields(cls):
        python_type = hints[f.name]
        if python_type not in SQL_TYPES:
            continue   # relation vers une autre classe : pas une colonne
        args: list[Any] = [SQL_TYPES[python_type]]
        if f.name in foreign_keys:
            args = [String(64), ForeignKey(foreign_keys[f.name], ondelete="CASCADE")]
        elif f.name in primary_key and python_type is str:
            args = [String(64)]
        columns.append(Column(f.name, *args, primary_key=f.name in primary_key, nullable=False))
    return Table(name, metadata, *columns)


metadata = MetaData()
agents = table_from_class(metadata, "agents", Agent, primary_key=["id"])
qualifications = table_from_class(
    metadata, "qualifications", Qualification,
    primary_key=["agent_id", "code"], foreign_keys={"agent_id": "agents.id"},
)
shifts = table_from_class(metadata, "shifts", Shift, primary_key=["id"])
assignments = table_from_class(
    metadata, "assignments", Assignment,
    primary_key=["id"], foreign_keys={"shift_id": "shifts.id", "agent_id": "agents.id"},
)

# Ordre de suppression (enfants d'abord) pour respecter les clés étrangères
TABLES_CHILD_FIRST = [assignments, qualifications, shifts, agents]

LABELS = {"postgres": "PostgreSQL", "mysql": "MySQL", "sqlite": "SQLite"}


def to_db(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def from_db(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc)


def natural_key(value: str) -> tuple[str, int]:
    """agt_2 avant agt_10 (tri par numéro, pas alphabétique)."""
    prefix, _, number = value.rpartition("_")
    return (prefix, int(number)) if number.isdigit() else (value, -1)


class SqlStorage(LoadAllStorage):
    def __init__(self, kind: str, url: str | URL) -> None:
        super().__init__()
        self.kind = kind
        self.label = LABELS[kind]
        self.url = make_url(url)
        self.engine = create_engine(self.url, pool_pre_ping=True)
        metadata.create_all(self.engine)   # crée les tables manquantes, ne touche pas aux existantes

    # --- Lecture ---
    def load(self) -> Schedule:
        with self.engine.connect() as conn:
            quals: dict[str, list[Qualification]] = {}
            # Sans ORDER BY, l'ordre dépend de la base (MySQL trie par clé primaire) : on le fixe
            for row in conn.execute(select(qualifications).order_by(qualifications.c.agent_id, qualifications.c.code)):
                quals.setdefault(row.agent_id, []).append(Qualification(**row._mapping))

            agent_list = [Agent(**row._mapping, qualifications=quals.get(row.id, [])) for row in conn.execute(select(agents))]
            shift_list = [
                Shift(**{**row._mapping, "start": from_db(row.start), "end": from_db(row.end)})
                for row in conn.execute(select(shifts))
            ]
            assignment_list = [Assignment(**row._mapping) for row in conn.execute(select(assignments))]

        return Schedule(
            agents=sorted(agent_list, key=lambda a: natural_key(a.id)),
            shifts=sorted(shift_list, key=lambda s: natural_key(s.id)),
            assignments=sorted(assignment_list, key=lambda a: natural_key(a.id)),
        )

    def is_empty(self) -> bool:
        with self.engine.connect() as conn:
            n_agents = conn.execute(select(func.count()).select_from(agents)).scalar_one()
            n_shifts = conn.execute(select(func.count()).select_from(shifts)).scalar_one()
        return n_agents == 0 and n_shifts == 0

    # --- Écriture ---
    def add_assignment(self, assignment: Assignment) -> None:
        with self.engine.begin() as conn:   # transaction : validée à la sortie du bloc
            conn.execute(insert(assignments).values(**row_of(assignment, assignments)))

    def replace_all(self, schedule: Schedule) -> None:
        with self.engine.begin() as conn:   # tout ou rien
            for table in TABLES_CHILD_FIRST:
                conn.execute(delete(table))

            rows = {
                agents: [row_of(a, agents) for a in schedule.agents],
                qualifications: [row_of(q, qualifications) for a in schedule.agents for q in a.qualifications],
                shifts: [row_of(s, shifts) for s in schedule.shifts],
                assignments: [row_of(a, assignments) for a in schedule.assignments],
            }
            for table in reversed(TABLES_CHILD_FIRST):   # parents d'abord
                if rows[table]:
                    conn.execute(insert(table), rows[table])

    def location(self) -> str:
        if self.url.get_backend_name() == "sqlite":
            return self.url.database or ":memory:"
        port = f":{self.url.port}" if self.url.port else ""
        return f"{self.url.host}{port}/{self.url.database}"   # jamais le mot de passe


def row_of(obj: Any, table: Table) -> dict[str, Any]:
    """Objet du modèle -> ligne de sa table (seulement les champs qui sont des colonnes)."""
    row = {c.name: getattr(obj, c.name) for c in table.columns}
    return {k: to_db(v) if isinstance(v, datetime) else v for k, v in row.items()}
