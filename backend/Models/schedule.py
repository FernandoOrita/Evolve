from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .agent import Agent
from .assignment import Assignment
from .shift import Shift


@dataclass
class Schedule:
    """Document racine : agents, quarts et affectations (le JSON complet)."""

    agents: list[Agent] = field(default_factory=list)
    shifts: list[Shift] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)

    # --- Recherche par id ---
    def get_agent(self, agent_id: str) -> Agent | None:
        return next((a for a in self.agents if a.id == agent_id), None)

    def get_shift(self, shift_id: str) -> Shift | None:
        return next((s for s in self.shifts if s.id == shift_id), None)

    # --- Relations ---
    def assignments_for_shift(self, shift_id: str) -> list[Assignment]:
        return [a for a in self.assignments if a.shift_id == shift_id]

    def assignments_for_agent(self, agent_id: str) -> list[Assignment]:
        return [a for a in self.assignments if a.agent_id == agent_id]

    def open_positions(self, shift_id: str) -> int:
        """Nombre de places encore à combler sur un quart."""
        shift = self.get_shift(shift_id)
        if shift is None:
            raise KeyError(f"Quart inconnu : {shift_id}")
        return max(0, shift.headcount - len(self.assignments_for_shift(shift_id)))

    # --- Disponibilité ---
    def is_agent_available(self, agent: Agent, shift: Shift) -> bool:
        """Un agent est disponible pour un quart s'il :
        1. détient toutes les qualifications exigées, valides jusqu'à la FIN du quart ;
        2. n'est pas déjà affecté à ce quart ;
        3. n'a aucune autre affectation dont le quart chevauche celui-ci.
        """
        if not agent.has_all_qualifications(shift.required_qualifications, shift.end.date()):
            return False

        for assignment in self.assignments_for_agent(agent.id):
            if assignment.shift_id == shift.id:
                return False
            other = self.get_shift(assignment.shift_id)
            if other is not None and other.overlaps(shift):
                return False
        return True

    def available_agents(self, shift_id: str) -> list[Agent]:
        """Agents qui peuvent être affectés au quart `shift_id`. KeyError si le quart n'existe pas."""
        shift = self.get_shift(shift_id)
        if shift is None:
            raise KeyError(f"Quart inconnu : {shift_id}")
        return [agent for agent in self.agents if self.is_agent_available(agent, shift)]

    # --- Conversion JSON ---
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Schedule:
        return cls(
            agents=[Agent.from_dict(a) for a in data.get("agents", [])],
            shifts=[Shift.from_dict(s) for s in data.get("shifts", [])],
            assignments=[Assignment.from_dict(a) for a in data.get("assignments", [])],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "agents": [a.to_dict() for a in self.agents],
            "shifts": [s.to_dict() for s in self.shifts],
            "assignments": [a.to_dict() for a in self.assignments],
        }
