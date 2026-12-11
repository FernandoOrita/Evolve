"""Contrat commun à tous les stockages, et l'implémentation « tout en mémoire » des stockages simples."""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from Models import Assignment, BookingConflictError, Schedule, Shift


@dataclass(frozen=True)
class AgentRef:
    """Ce que l'API renvoie pour un agent disponible : id et nom (sans les qualifications)."""

    id: str
    name: str

    def to_dict(self) -> dict[str, str]:
        return {"id": self.id, "name": self.name}


@dataclass(frozen=True)
class AgentPage:
    """Une page d'agents disponibles, triés par id. next_cursor = id à passer pour la page suivante."""

    items: list[AgentRef] = field(default_factory=list)
    next_cursor: str | None = None


class Storage(ABC):
    """Ce que l'API demande au stockage. Chaque méthode correspond à un besoin précis de l'API,
    pour qu'une base de données ne lise que les lignes utiles (pas tout le planning)."""

    #: Identifiant technique (valeur de STORAGE) et nom affiché dans le frontend
    kind: str = ""
    label: str = ""
    #: Comment l'atomicité d'une réservation est garantie (affiché dans le frontend)
    atomicity: str = ""
    #: True si plusieurs processus (workers gunicorn, instances) peuvent écrire en même temps sans risque
    supports_multiple_writers: bool = False

    # --- Utilisé par l'API ---
    @abstractmethod
    def get_shift(self, shift_id: str) -> Shift | None:
        """Le quart, ou None s'il n'existe pas."""

    @abstractmethod
    def available_agents(self, shift: Shift, limit: int, after: str | None = None) -> AgentPage:
        """Agents disponibles pour le quart, triés par id, au plus `limit`, d'id > `after`."""

    @abstractmethod
    def book(self, shift_id: str, agent_id: str) -> Assignment:
        """Réservation ATOMIQUE : vérifie et enregistre d'un seul bloc.

        Lève ShiftNotFoundError / AgentNotFoundError (404), ShiftFullError (409),
        AgentUnavailableError (422) ou BookingConflictError (409, une autre réservation est en cours).
        En cas d'erreur, rien n'est écrit.
        """

    # --- Initialisation, outils et tests ---
    @abstractmethod
    def load(self) -> Schedule:
        """Export complet. Lent sur de gros volumes : jamais utilisé par les endpoints."""

    @abstractmethod
    def replace_all(self, schedule: Schedule) -> None:
        """Remplace tout le contenu (initialisation depuis un fichier JSON)."""

    @abstractmethod
    def is_empty(self) -> bool:
        """True s'il n'y a encore aucune donnée (ni agent ni quart)."""

    @abstractmethod
    def location(self) -> str:
        """Où sont les données, SANS mot de passe (affiché dans le frontend)."""

    def describe(self) -> dict[str, Any]:
        return {"type": self.kind, "label": self.label, "location": self.location(), "atomicity": self.atomicity}


def paginate(agents: list[AgentRef], limit: int, after: str | None) -> AgentPage:
    """Pagination par curseur (keyset) : tri par id, on garde ceux qui viennent après `after`."""
    remaining = sorted((a for a in agents if after is None or a.id > after), key=lambda a: a.id)
    page = remaining[:limit]
    next_cursor = page[-1].id if len(remaining) > limit else None
    return AgentPage(items=page, next_cursor=next_cursor)


class LoadAllStorage(Storage):
    """Stockages simples (JSON, SQLite, MySQL, MongoDB, DynamoDB) : on charge tout le planning et
    la logique de Schedule décide. Correct mais en O(taille des données) : pour le développement,
    les démos et les petits volumes. En production, utiliser PostgreSQL (PostgresStorage).

    Atomicité : un verrou du processus, pris SANS attendre. Si une réservation est déjà en train
    d'écrire, la suivante échoue tout de suite (BookingConflictError -> 409). Ce verrou ne protège
    qu'un seul processus : ces stockages tournent donc avec un seul worker gunicorn.
    """

    atomicity = "verrou du processus (1 seul worker) : une réservation concurrente échoue immédiatement"
    supports_multiple_writers = False

    def __init__(self) -> None:
        self._write_lock = threading.Lock()

    @abstractmethod
    def add_assignment(self, assignment: Assignment) -> None:
        """Enregistre une affectation déjà validée par Schedule.book."""

    def get_shift(self, shift_id: str) -> Shift | None:
        return self.load().get_shift(shift_id)

    def available_agents(self, shift: Shift, limit: int, after: str | None = None) -> AgentPage:
        agents = self.load().available_agents(shift.id)
        return paginate([AgentRef(a.id, a.name) for a in agents], limit, after)

    def book(self, shift_id: str, agent_id: str) -> Assignment:
        if not self._write_lock.acquire(blocking=False):   # ne pas attendre : échouer tout de suite
            raise BookingConflictError("Une autre réservation est en cours d'enregistrement : réessayez")
        try:
            schedule = self.load()
            assignment = schedule.book(shift_id, agent_id)   # toutes les vérifications, sans rien écrire
            self.add_assignment(assignment)
            return assignment
        finally:
            self._write_lock.release()
