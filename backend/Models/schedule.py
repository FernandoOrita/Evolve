from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .agent import Agent
from .assignment import Assignment
from .errors import AgentNotFoundError, AgentUnavailableError, ShiftFullError, ShiftNotFoundError
from .shift import Shift

ASSIGNMENT_ID = re.compile(r"^asg_(\d+)$")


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
    def unavailability_reason(self, agent: Agent, shift: Shift) -> str | None:
        """Pourquoi l'agent ne peut pas prendre ce quart, ou None s'il est disponible.

        Un agent est disponible pour un quart s'il :
        1. détient toutes les qualifications exigées, avec expiresOn le jour du DÉBUT du quart ou après
           (énoncé : « expiresOn on or after the shift's start ») ;
        2. n'est pas déjà affecté à ce quart ;
        3. n'a aucune autre affectation dont le quart chevauche celui-ci.
        """
        missing = [
            code for code in shift.required_qualifications
            if not agent.has_qualification(code, shift.start.date())
        ]

        if missing:
            return f"Qualification manquante ou expirée : {', '.join(missing)}"

        for assignment in self.assignments_for_agent(agent.id):
            if assignment.shift_id == shift.id:
                return f"Déjà affecté au quart {shift.id}"
            other = self.get_shift(assignment.shift_id)
            if other is not None and other.overlaps(shift):
                return f"Déjà affecté au quart {other.id}, qui chevauche {shift.id}"
        return None

    def is_agent_available(self, agent: Agent, shift: Shift) -> bool:
        return self.unavailability_reason(agent, shift) is None

    def available_agents(self, shift_id: str) -> list[Agent]:
        """Agents qui peuvent être affectés au quart `shift_id`. KeyError si le quart n'existe pas."""
        shift = self.get_shift(shift_id)
        if shift is None:
            raise KeyError(f"Quart inconnu : {shift_id}")
        return [agent for agent in self.agents if self.is_agent_available(agent, shift)]

    # --- Réservation ---
    def next_assignment_id(self) -> str:
        """asg_<plus grand numéro existant + 1> (asg_1 s'il n'y en a aucun)."""
        numbers = [int(m.group(1)) for a in self.assignments if (m := ASSIGNMENT_ID.match(a.id))]
        return f"asg_{max(numbers, default=0) + 1}"

    def book(self, shift_id: str, agent_id: str) -> Assignment:
        """Affecte l'agent au quart et retourne la nouvelle affectation.

        Toutes les vérifications passent AVANT la modification : si une erreur est levée,
        self.assignments est inchangé.
        Ordre : quart inconnu, agent inconnu (404) -> quart complet (409) -> agent indisponible (422).
        """
        shift = self.get_shift(shift_id)
        if shift is None:
            raise ShiftNotFoundError(f"Quart introuvable : {shift_id}")
        agent = self.get_agent(agent_id)
        if agent is None:
            raise AgentNotFoundError(f"Agent introuvable : {agent_id}")
        if self.open_positions(shift_id) == 0:
            raise ShiftFullError(f"Le quart {shift_id} est complet ({shift.headcount}/{shift.headcount})")
        reason = self.unavailability_reason(agent, shift)
        if reason is not None:
            raise AgentUnavailableError(f"{agent.name} n'est pas disponible pour {shift_id} : {reason}")

        assignment = Assignment(id=self.next_assignment_id(), shift_id=shift_id, agent_id=agent_id)
        self.assignments.append(assignment)
        return assignment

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
