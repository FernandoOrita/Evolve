from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from .qualification import Qualification


@dataclass
class Agent:
    """Agent de sécurité et ses qualifications."""

    id: str
    name: str
    qualifications: list[Qualification] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Cohérence parent/enfant : chaque qualification doit pointer vers cet agent
        for q in self.qualifications:
            if q.agent_id != self.id:
                raise ValueError(
                    f"Qualification {q.code} rattachée à l'agent {q.agent_id}, pas à {self.id}"
                )

    def add_qualification(self, code: str, expires_on: date) -> Qualification:
        """Crée la qualification avec le bon agent_id (évite de l'oublier ou de se tromper)."""
        qualification = Qualification(agent_id=self.id, code=code, expires_on=expires_on)
        self.qualifications.append(qualification)
        return qualification

    def has_qualification(self, code: str, on: date) -> bool:
        """True si l'agent détient `code` et qu'elle est encore valide à la date `on`."""
        return any(q.code == code and q.is_valid_on(on) for q in self.qualifications)

    def has_all_qualifications(self, codes: list[str], on: date) -> bool:
        return all(self.has_qualification(code, on) for code in codes)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Agent:
        agent_id = data["id"]
        return cls(
            id=agent_id,
            name=data["name"],
            # L'id du parent est transmis à chaque enfant imbriqué
            qualifications=[Qualification.from_dict(q, agent_id=agent_id) for q in data.get("qualifications", [])],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "qualifications": [q.to_dict() for q in self.qualifications],
        }
    def to_available_agent_dto(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
        }
