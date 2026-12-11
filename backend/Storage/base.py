"""Contrat commun à tous les stockages (JSON, SQL, MongoDB, DynamoDB)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from Models import Assignment, Schedule


class Storage(ABC):
    """Lit et écrit le planning, quel que soit le support.

    La logique métier (disponibilité, réservation) reste dans Schedule : un stockage ne fait
    que charger les données et enregistrer ce qui change.
    """

    #: Identifiant technique (valeur de STORAGE) et nom affiché dans le frontend
    kind: str = ""
    label: str = ""

    @abstractmethod
    def load(self) -> Schedule:
        """Tout le planning : agents (avec qualifications), quarts, affectations."""

    @abstractmethod
    def add_assignment(self, assignment: Assignment) -> None:
        """Enregistre une nouvelle affectation (déjà validée par Schedule.book)."""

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
        return {"type": self.kind, "label": self.label, "location": self.location()}
