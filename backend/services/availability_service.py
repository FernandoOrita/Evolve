"""Cas d'usage « quels agents peuvent prendre ce quart ? » (GET available-agents)."""

from __future__ import annotations

from models import AgentPage, ShiftNotFoundError
from repositories import ScheduleRepository

from .errors import InvalidRequestError

# Pagination par curseur : taille de page
DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 1000


class AvailabilityService:
    def __init__(self, repository: ScheduleRepository) -> None:
        self.repository = repository

    def available_agents(self, shift_id: str, limit: int = DEFAULT_PAGE_SIZE, cursor: str | None = None) -> AgentPage:
        """Agents qualifiés, non affectés à ce quart et sans autre quart qui le chevauche, triés par id,
        au plus `limit`, d'id > `cursor`.

        Lève InvalidRequestError (limit hors bornes) ou ShiftNotFoundError (quart inconnu).
        """
        if not 1 <= limit <= MAX_PAGE_SIZE:
            raise InvalidRequestError(f"limit doit être un entier entre 1 et {MAX_PAGE_SIZE}")
        shift = self.repository.get_shift(shift_id)
        if shift is None:
            raise ShiftNotFoundError(f"Quart introuvable : {shift_id}")
        return self.repository.available_agents(shift, limit=limit, after=cursor or None)
