"""Cas d'usage « affecter un agent à un quart » (POST assignments)."""

from __future__ import annotations

from typing import Any

from models import Assignment
from repositories import ScheduleRepository

from .errors import InvalidRequestError


class BookingService:
    def __init__(self, repository: ScheduleRepository) -> None:
        self.repository = repository

    def book(self, shift_id: str, agent_id: Any) -> Assignment:
        """Valide la demande, puis délègue au dépôt la réservation ATOMIQUE (vérifier + écrire d'un bloc :
        verrou du processus en JSON, transaction et verrous de ligne en PostgreSQL).

        Lève InvalidRequestError (400) ou une BookingError : ShiftNotFoundError / AgentNotFoundError (404),
        ShiftFullError / BookingConflictError (409), AgentUnavailableError (422). Rien n'est écrit en cas d'erreur.
        """
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise InvalidRequestError('Corps attendu : {"agentId": "<id de l\'agent>"}')
        return self.repository.book(shift_id, agent_id)
