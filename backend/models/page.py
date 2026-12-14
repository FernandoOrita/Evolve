"""Ce que l'API renvoie pour GET available-agents : une page d'agents (id, nom)."""

from __future__ import annotations

from dataclasses import dataclass, field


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
